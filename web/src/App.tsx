
import { useEffect, useRef, useState } from "react";
import axios from "axios";
import * as maplibregl from "maplibre-gl";
import type { Map as MapLibreMap, Marker } from "maplibre-gl";

import {
  Activity,
  AlertCircle,
  BarChart3,
  Bell,
  ClipboardList,
  Crosshair,
  Download,
  FolderKanban,
  LayoutDashboard,
  Map as MapIcon,
  MapPin,
  Menu,
  RefreshCw,
  Search,
  Settings,
  Users,
  X,
  LocateFixed,
  Building2,
  Route,
  Globe2,
  ChevronRight,
  SlidersHorizontal,
} from "lucide-react";

import "maplibre-gl/dist/maplibre-gl.css";
import "./App.css";

const API_URL =
  import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

const navigation = [
  { name: "Overview", icon: LayoutDashboard },
  { name: "GIS Explorer", icon: MapIcon },
  { name: "Projects", icon: FolderKanban },
  { name: "Surveys", icon: ClipboardList },
  { name: "Field Workers", icon: Users },
  { name: "Analytics", icon: BarChart3 },
];

type Facility = {
  osm_id: number;
  osm_type: string;
  name: string;
  category: string;
  latitude: number;
  longitude: number;
  distance_meters: number;
  distance_km: number;
  address?: string;
  tags?: Record<string, string>;
};

type SearchResponse = {
  total: number;
  results: Facility[];
  category_counts?: Record<string, number>;
  source?: string;
  attribution?: string;
};

const categoryColors: Record<string, string> = {
  hospital: "#ef6464",
  school: "#438bea",
  road: "#e5a93d",
};

function escapeHtml(value: string) {
  return value.replace(/[&<>"']/g, (char) => {
    const entities: Record<string, string> = {
      "&": "&amp;",
      "<": "&lt;",
      ">": "&gt;",
      '"': "&quot;",
      "'": "&#039;",
    };
    return entities[char] || char;
  });
}

function App() {
  const [activePage, setActivePage] = useState("Overview");
  const [sidebarOpen, setSidebarOpen] = useState(true);

  const [latitude, setLatitude] = useState("");
  const [longitude, setLongitude] = useState("");
  const [radius, setRadius] = useState("5");

  const [categories, setCategories] = useState([
    "hospital",
    "school",
    "road",
  ]);

  const [facilities, setFacilities] = useState<Facility[]>([]);
  const [searchCenter, setSearchCenter] =
    useState<[number, number] | null>(null);

  const [loading, setLoading] = useState(false);
  const [locating, setLocating] = useState(false);
  const [error, setError] = useState("");
  const [source, setSource] = useState("");
  const [attribution, setAttribution] = useState("");
  const [mapReady, setMapReady] = useState(false);
  const [mapError, setMapError] = useState("");
  const [mobileSidebar, setMobileSidebar] = useState(false);

  const mapContainer = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<MapLibreMap | null>(null);
  const markersRef = useRef<Marker[]>([]);

  // Initialize map when GIS Explorer is opened.
  useEffect(() => {
    if (
      activePage !== "GIS Explorer" ||
      !mapContainer.current ||
      mapRef.current
    ) {
      return;
    }

    setMapError("");

    const map = new maplibregl.Map({
      container: mapContainer.current,
      center: [88.3639, 22.5726],
      zoom: 11,
      minZoom: 3,
      maxZoom: 19,
      style: {
        version: 8,
        sources: {
          osm: {
            type: "raster",
            tiles: [
              "https://tile.openstreetmap.org/{z}/{x}/{y}.png",
            ],
            tileSize: 256,
            attribution: "© OpenStreetMap contributors",
          },
        },
        layers: [
          {
            id: "osm",
            type: "raster",
            source: "osm",
          },
        ],
      },
    });

    mapRef.current = map;

    map.addControl(
      new maplibregl.NavigationControl(),
      "top-right"
    );

    map.addControl(
      new maplibregl.ScaleControl({ unit: "metric" }),
      "bottom-left"
    );

    map.on("load", () => {
      setMapReady(true);
      setMapError("");
      map.resize();
    });

    map.on("error", () => {
      setMapError(
        "Some map tiles could not be loaded. Check your internet connection."
      );
    });

    const resizeTimer = window.setTimeout(() => {
      map.resize();
    }, 200);

    return () => {
      window.clearTimeout(resizeTimer);

      markersRef.current.forEach((marker) => marker.remove());
      markersRef.current = [];

      map.remove();
      mapRef.current = null;
      setMapReady(false);
    };
  }, [activePage]);

  // Render facility markers after map has loaded.
  useEffect(() => {
    const map = mapRef.current;

    if (
      activePage !== "GIS Explorer" ||
      !map ||
      !mapReady
    ) {
      return;
    }

    markersRef.current.forEach((marker) => marker.remove());
    markersRef.current = [];

    if (searchCenter) {
      const centerMarker = new maplibregl.Marker({
        color: "#182d4e",
      })
        .setLngLat(searchCenter)
        .setPopup(
          new maplibregl.Popup().setText("Search location")
        )
        .addTo(map);

      markersRef.current.push(centerMarker);
    }

    facilities.forEach((facility) => {
      const color =
        categoryColors[facility.category] || "#777777";

      const popup = new maplibregl.Popup({
        offset: 25,
      }).setHTML(
        `<strong>${escapeHtml(facility.name)}</strong>
        <br/>${escapeHtml(facility.category)}
        <br/>${facility.distance_km.toFixed(2)} km away`
      );

      const marker = new maplibregl.Marker({ color })
        .setLngLat([
          facility.longitude,
          facility.latitude,
        ])
        .setPopup(popup)
        .addTo(map);

      markersRef.current.push(marker);
    });

    if (searchCenter) {
      map.flyTo({
        center: searchCenter,
        zoom: 13,
        essential: true,
      });
    }
  }, [facilities, searchCenter, mapReady, activePage]);

  function getAuthHeaders() {
    const token =
      localStorage.getItem("access_token") ||
      localStorage.getItem("token");

    return token
      ? { Authorization: `Bearer ${token}` }
      : {};
  }

  function useMyLocation() {
    setError("");

    if (!navigator.geolocation) {
      setError("Geolocation is not supported by this browser.");
      return;
    }

    setLocating(true);

    navigator.geolocation.getCurrentPosition(
      (position) => {
        const lat = position.coords.latitude;
        const lon = position.coords.longitude;

        setLatitude(lat.toFixed(6));
        setLongitude(lon.toFixed(6));
        setSearchCenter([lon, lat]);
        setLocating(false);
      },
      (geoError) => {
        setLocating(false);

        setError(
          geoError.code === 1
            ? "Location permission denied. Enter coordinates manually or allow location access."
            : "Could not get your location. Check your device location settings."
        );
      },
      {
        enableHighAccuracy: true,
        timeout: 15000,
        maximumAge: 30000,
      }
    );
  }

  async function searchNearby() {
    setError("");
    setFacilities([]);

    const lat = Number(latitude);
    const lon = Number(longitude);
    const radiusValue = Number(radius);

    if (
      !latitude.trim() ||
      !longitude.trim() ||
      !Number.isFinite(lat) ||
      !Number.isFinite(lon) ||
      lat < -90 ||
      lat > 90 ||
      lon < -180 ||
      lon > 180
    ) {
      setError(
        "Enter valid latitude (-90 to 90) and longitude (-180 to 180)."
      );
      return;
    }

    if (categories.length === 0) {
      setError("Select at least one facility category.");
      return;
    }

    if (
      !Number.isFinite(radiusValue) ||
      radiusValue <= 0 ||
      radiusValue > 50
    ) {
      setError(
        "Radius must be greater than 0 and no more than 50 km."
      );
      return;
    }

    setLoading(true);

    const center: [number, number] = [lon, lat];
    setSearchCenter(center);

    try {
      const response = await axios.get<SearchResponse>(
        `${API_URL}/gis/nearby-facilities`,
        {
          params: {
            latitude: lat,
            longitude: lon,
            radius_km: radiusValue,
            categories,
          },
          paramsSerializer: {
            serialize: (params) =>
              Object.entries(params)
                .flatMap(([key, value]) =>
                  Array.isArray(value)
                    ? value.map(
                        (item) =>
                          `${encodeURIComponent(key)}=${encodeURIComponent(String(item))}`
                      )
                    : [
                        `${encodeURIComponent(key)}=${encodeURIComponent(String(value))}`,
                      ]
                )
                .join("&"),
          },
          headers: getAuthHeaders(),
          timeout: 45000,
        }
      );

      setFacilities(response.data.results || []);
      setSource(response.data.source || "OpenStreetMap");
      setAttribution(
        response.data.attribution ||
          "© OpenStreetMap contributors"
      );
    } catch (err: unknown) {
      if (axios.isAxiosError(err)) {
        if (err.response?.status === 401) {
          setError(
            "Authentication required. Sign in and try again."
          );
        } else if (err.response?.status === 403) {
          setError(
            "Your account does not have permission to perform this search."
          );
        } else if (err.response?.data?.detail) {
          setError(String(err.response.data.detail));
        } else if (err.code === "ECONNABORTED") {
          setError(
            "The facility search timed out. Try a smaller radius."
          );
        } else {
          setError(
            "Could not reach the GIS service. Check that the FastAPI backend is running on port 8000."
          );
        }
      } else {
        setError("An unexpected GIS search error occurred.");
      }
    } finally {
      setLoading(false);
    }
  }

  function toggleCategory(category: string) {
    setCategories((current) =>
      current.includes(category)
        ? current.filter((item) => item !== category)
        : [...current, category]
    );
  }

  function exportGeoJSON() {
    const geojson = {
      type: "FeatureCollection",
      features: facilities.map((facility) => ({
        type: "Feature",
        geometry: {
          type: "Point",
          coordinates: [
            facility.longitude,
            facility.latitude,
          ],
        },
        properties: {
          name: facility.name,
          category: facility.category,
          distance_km: facility.distance_km,
          osm_id: facility.osm_id,
          address: facility.address || "",
        },
      })),
    };

    const blob = new Blob(
      [JSON.stringify(geojson, null, 2)],
      { type: "application/geo+json" }
    );

    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");

    link.href = url;
    link.download = "geofield-nearby-facilities.geojson";
    link.click();

    URL.revokeObjectURL(url);
  }

  function focusFacility(facility: Facility) {
    mapRef.current?.flyTo({
      center: [
        facility.longitude,
        facility.latitude,
      ],
      zoom: 16,
      essential: true,
    });
  }

  function countFor(category: string) {
    return facilities.filter(
      (item) => item.category === category
    ).length;
  }

  function openPage(page: string) {
    setActivePage(page);
    setMobileSidebar(false);
  }

  return (
    <div className="app-shell">
      {mobileSidebar && (
        <button
          className="mobile-overlay"
          onClick={() => setMobileSidebar(false)}
          aria-label="Close navigation"
        />
      )}

      <aside
        className={`sidebar ${sidebarOpen ? "" : "sidebar-closed"} ${
          mobileSidebar ? "mobile-open" : ""
        }`}
      >
        <div className="brand">
          <div className="brand-icon">
            <Crosshair size={23} />
          </div>

          <div className="brand-copy">
            <h2>GeoField</h2>
            <span>INTELLIGENCE</span>
          </div>

          <button
            className="mobile-close"
            onClick={() => setMobileSidebar(false)}
            aria-label="Close menu"
          >
            <X size={20} />
          </button>
        </div>

        <div className="workspace-label">WORKSPACE</div>

        <nav className="navigation">
          {navigation.map(({ name, icon: Icon }) => (
            <button
              key={name}
              className={`nav-item ${
                activePage === name ? "active" : ""
              }`}
              onClick={() => openPage(name)}
            >
              <Icon size={19} />
              <span>{name}</span>

              {activePage === name && (
                <span className="nav-active-indicator" />
              )}
            </button>
          ))}
        </nav>

        <div className="workspace-label settings-label">
          PREFERENCES
        </div>

        <button
          className={`nav-item ${
            activePage === "Settings" ? "active" : ""
          }`}
          onClick={() => openPage("Settings")}
        >
          <Settings size={19} />
          <span>Settings</span>
        </button>

        <div className="sidebar-spacer" />

        <div className="sidebar-status">
          <span className="status-pulse" />
          <div>
            <strong>Workspace active</strong>
            <span>GIS services workspace</span>
          </div>
        </div>

        <div className="sidebar-profile">
          <div className="profile-avatar">RB</div>
          <div className="profile-info">
            <strong>Administrator</strong>
            <span>System Manager</span>
          </div>
          <Settings size={17} />
        </div>
      </aside>

      <main className="main-content">
        <header className="topbar">
          <div className="topbar-left">
            <button
              className="icon-button menu-button"
              onClick={() => {
                if (window.innerWidth <= 900) {
                  setMobileSidebar(true);
                } else {
                  setSidebarOpen(!sidebarOpen);
                }
              }}
              aria-label="Toggle sidebar"
            >
              <Menu size={21} />
            </button>

            <div className="breadcrumb">
              <span>Workspace</span>
              <ChevronRight size={14} />
              <strong>{activePage}</strong>
            </div>
          </div>

          <div className="topbar-actions">
            <div className="system-status">
              <span className="status-pulse" />
              System workspace
            </div>

            <button
              className="icon-button notification-button"
              aria-label="Notifications"
              title="Notifications"
            >
              <Bell size={19} />
            </button>

            <div className="top-avatar">RB</div>
          </div>
        </header>

        <div className="page-content">
          {activePage === "Overview" && (
            <>
              <section className="page-heading overview-heading">
                <div>
                  <div className="eyebrow">
                    <Globe2 size={14} />
                    GEOSPATIAL OPERATIONS CENTER
                  </div>

                  <h1>Command Center</h1>

                  <p>
                    Monitor geographic assets, field activity and location intelligence.
                  </p>
                </div>

                <button
                  className="primary-button"
                  onClick={() => openPage("GIS Explorer")}
                >
                  <Crosshair size={17} />
                  Launch GIS Explorer
                </button>
              </section>

              <section className="stats-grid">
                <StatCard
                  title="Facilities discovered"
                  value={String(facilities.length)}
                  caption="Latest GIS search"
                  icon={<Building2 size={21} />}
                  color="blue"
                />

                <StatCard
                  title="Hospitals"
                  value={String(countFor("hospital"))}
                  caption="Healthcare locations"
                  icon={<Activity size={21} />}
                  color="red"
                />

                <StatCard
                  title="Schools"
                  value={String(countFor("school"))}
                  caption="Education locations"
                  icon={<Users size={21} />}
                  color="purple"
                />

                <StatCard
                  title="Road features"
                  value={String(countFor("road"))}
                  caption="Road network features"
                  icon={<Route size={21} />}
                  color="amber"
                />
              </section>

              <section className="overview-grid">
                <div className="panel overview-map-card">
                  <div className="panel-heading">
                    <div>
                      <span className="section-kicker">GEOSPATIAL VIEW</span>
                      <h2>Explore your territory</h2>
                      <p>
                        Open the GIS workspace to search and inspect nearby facilities.
                      </p>
                    </div>

                    <span className="panel-icon">
                      <MapIcon size={20} />
                    </span>
                  </div>

                  <div className="overview-map-art">
                    <div className="map-art-grid" />
                    <div className="map-art-road road-one" />
                    <div className="map-art-road road-two" />
                    <div className="map-art-road road-three" />
                    <div className="map-art-water" />
                    <div className="map-art-pin pin-one">
                      <MapPin size={20} />
                    </div>
                    <div className="map-art-pin pin-two">
                      <MapPin size={20} />
                    </div>
                    <div className="map-art-pin pin-three">
                      <MapPin size={20} />
                    </div>
                    <div className="map-art-label">
                      GEOSPATIAL OPERATIONS
                    </div>
                  </div>

                  <div className="overview-map-footer">
                    <div>
                      <span className="status-pulse" />
                      <span>Interactive mapping available</span>
                    </div>

                    <button
                      className="text-action"
                      onClick={() => openPage("GIS Explorer")}
                    >
                      Open map <ChevronRight size={16} />
                    </button>
                  </div>
                </div>

                <div className="panel quick-actions-card">
                  <div className="panel-heading">
                    <div>
                      <span className="section-kicker">GET STARTED</span>
                      <h2>Workspace modules</h2>
                      <p>Access the main field intelligence tools.</p>
                    </div>

                    <span className="panel-icon">
                      <SlidersHorizontal size={20} />
                    </span>
                  </div>

                  <div className="quick-action-list">
                    <QuickAction
                      icon={<MapIcon size={19} />}
                      title="GIS Explorer"
                      description="Search facilities and map locations"
                      onClick={() => openPage("GIS Explorer")}
                    />

                    <QuickAction
                      icon={<FolderKanban size={19} />}
                      title="Projects"
                      description="Manage geographic projects"
                      onClick={() => openPage("Projects")}
                    />

                    <QuickAction
                      icon={<ClipboardList size={19} />}
                      title="Surveys"
                      description="Review field survey records"
                      onClick={() => openPage("Surveys")}
                    />

                    <QuickAction
                      icon={<Users size={19} />}
                      title="Field Workers"
                      description="View workforce operations"
                      onClick={() => openPage("Field Workers")}
                    />
                  </div>
                </div>
              </section>

              <section className="panel overview-bottom-panel">
                <div>
                  <span className="section-kicker">
                    LOCATION INTELLIGENCE
                  </span>

                  <h2>Start with a geographic search</h2>

                  <p>
                    Search around a GPS position or manually entered coordinates.
                    Explore nearby healthcare, education and road features.
                  </p>
                </div>

                <button
                  className="primary-button"
                  onClick={() => openPage("GIS Explorer")}
                >
                  <Search size={17} />
                  Start location search
                </button>
              </section>
            </>
          )}

          {activePage === "GIS Explorer" && (
            <>
              <section className="page-heading gis-heading">
                <div>
                  <div className="eyebrow">
                    <Globe2 size={14} />
                    GEOSPATIAL OPERATIONS
                  </div>

                  <h1>GIS Explorer</h1>

                  <p>
                    Discover nearby infrastructure and inspect geographic features.
                  </p>
                </div>

                <div className="map-source-pill">
                  <span className="status-pulse" />
                  OpenStreetMap data
                </div>
              </section>

              <section className="gis-workspace">
                <aside className="panel gis-control-panel">
                  <div className="gis-panel-title">
                    <div className="panel-icon">
                      <SlidersHorizontal size={19} />
                    </div>

                    <div>
                      <h2>Search controls</h2>
                      <p>Configure your geographic search</p>
                    </div>
                  </div>

                  <div className="gis-control-section">
                    <label className="control-label">
                      SEARCH LOCATION
                    </label>

                    <div className="coordinate-field">
                      <label>Latitude</label>
                      <input
                        value={latitude}
                        onChange={(event) =>
                          setLatitude(event.target.value)
                        }
                        placeholder="22.5726"
                        inputMode="decimal"
                      />
                    </div>

                    <div className="coordinate-field">
                      <label>Longitude</label>
                      <input
                        value={longitude}
                        onChange={(event) =>
                          setLongitude(event.target.value)
                        }
                        placeholder="88.3639"
                        inputMode="decimal"
                      />
                    </div>

                    <button
                      className="location-button"
                      onClick={useMyLocation}
                      disabled={locating}
                    >
                      {locating ? (
                        <RefreshCw
                          size={16}
                          className="spin-icon"
                        />
                      ) : (
                        <LocateFixed size={16} />
                      )}

                      {locating
                        ? "Locating device..."
                        : "Use my current location"}
                    </button>
                  </div>

                  <div className="gis-control-section">
                    <label className="control-label">
                      SEARCH RADIUS
                    </label>

                    <select
                      className="control-select"
                      value={radius}
                      onChange={(event) =>
                        setRadius(event.target.value)
                      }
                    >
                      <option value="1">1 kilometre</option>
                      <option value="2">2 kilometres</option>
                      <option value="5">5 kilometres</option>
                      <option value="10">10 kilometres</option>
                      <option value="20">20 kilometres</option>
                      <option value="50">50 kilometres</option>
                    </select>
                  </div>

                  <div className="gis-control-section">
                    <label className="control-label">
                      MAP FEATURES
                    </label>

                    <div className="layer-option">
                      <span className="layer-symbol hospital-symbol">
                        <Activity size={15} />
                      </span>
                      <span>Hospitals</span>
                      <input
                        type="checkbox"
                        checked={categories.includes("hospital")}
                        onChange={() =>
                          toggleCategory("hospital")
                        }
                      />
                    </div>

                    <div className="layer-option">
                      <span className="layer-symbol school-symbol">
                        <Building2 size={15} />
                      </span>
                      <span>Schools</span>
                      <input
                        type="checkbox"
                        checked={categories.includes("school")}
                        onChange={() =>
                          toggleCategory("school")
                        }
                      />
                    </div>

                    <div className="layer-option">
                      <span className="layer-symbol road-symbol">
                        <Route size={15} />
                      </span>
                      <span>Road features</span>
                      <input
                        type="checkbox"
                        checked={categories.includes("road")}
                        onChange={() =>
                          toggleCategory("road")
                        }
                      />
                    </div>
                  </div>

                  <button
                    className="primary-button search-submit"
                    onClick={searchNearby}
                    disabled={loading}
                  >
                    {loading ? (
                      <RefreshCw
                        size={17}
                        className="spin-icon"
                      />
                    ) : (
                      <Search size={17} />
                    )}

                    {loading ? "Searching..." : "Search nearby"}
                  </button>

                  {error && (
                    <div className="gis-error">
                      <AlertCircle size={17} />
                      <span>{error}</span>
                    </div>
                  )}

                  <div className="data-provider-note">
                    <Globe2 size={15} />
                    <span>
                      Facility data provided by OpenStreetMap.
                    </span>
                  </div>
                </aside>

                <div className="gis-map-column">
                  <div className="panel map-workspace-panel">
                    <div className="map-toolbar">
                      <div>
                        <span className="map-toolbar-label">
                          MAP CANVAS
                        </span>
                        <strong>Geographic workspace</strong>
                      </div>

                      <div className="map-toolbar-right">
                        <span className="map-status">
                          <span className="status-pulse" />
                          {mapReady ? "Map ready" : "Loading map"}
                        </span>
                      </div>
                    </div>

                    <div className="map-canvas-wrap">
                      <div
                        ref={mapContainer}
                        className="gis-map"
                      />

                      {!mapReady && (
                        <div className="map-loading-overlay">
                          <RefreshCw
                            size={24}
                            className="spin-icon"
                          />
                          <strong>Preparing map workspace</strong>
                          <span>Loading geographic tiles...</span>
                        </div>
                      )}

                      {mapError && (
                        <div className="map-warning">
                          <AlertCircle size={16} />
                          {mapError}
                        </div>
                      )}

                      <div className="map-coordinate-badge">
                        <Crosshair size={14} />
                        {searchCenter
                          ? `${searchCenter[1].toFixed(4)}, ${searchCenter[0].toFixed(4)}`
                          : "22.5726, 88.3639"}
                      </div>
                    </div>

                    <div className="map-legend">
                      <span className="legend-title">
                        MAP LEGEND
                      </span>
                      <span>
                        <i className="legend-dot search-dot" />
                        Search point
                      </span>
                      <span>
                        <i className="legend-dot hospital-dot" />
                        Hospitals
                      </span>
                      <span>
                        <i className="legend-dot school-dot" />
                        Schools
                      </span>
                      <span>
                        <i className="legend-dot road-dot" />
                        Roads
                      </span>
                    </div>
                  </div>

                  <div className="gis-result-summary">
                    <div className="result-summary-item">
                      <span>Facilities found</span>
                      <strong>{facilities.length}</strong>
                    </div>

                    <div className="result-summary-item">
                      <span>Hospitals</span>
                      <strong>{countFor("hospital")}</strong>
                    </div>

                    <div className="result-summary-item">
                      <span>Schools</span>
                      <strong>{countFor("school")}</strong>
                    </div>

                    <div className="result-summary-item">
                      <span>Road features</span>
                      <strong>{countFor("road")}</strong>
                    </div>
                  </div>
                </div>
              </section>

              <section className="panel results-panel">
                <div className="results-heading">
                  <div>
                    <span className="section-kicker">
                      DISCOVERED FEATURES
                    </span>

                    <h2>Search results</h2>

                    <p>
                      {facilities.length} geographic features in the current search.
                    </p>
                  </div>

                  <button
                    className="secondary-button"
                    onClick={exportGeoJSON}
                    disabled={!facilities.length}
                  >
                    <Download size={16} />
                    Export GeoJSON
                  </button>
                </div>

                {facilities.length > 0 ? (
                  <div className="gis-results-table-wrap">
                    <table className="gis-results-table">
                      <thead>
                        <tr>
                          <th>Feature name</th>
                          <th>Category</th>
                          <th>Distance</th>
                          <th>Address</th>
                          <th>Action</th>
                        </tr>
                      </thead>

                      <tbody>
                        {facilities.map((facility) => (
                          <tr
                            key={`${facility.osm_type}-${facility.osm_id}`}
                          >
                            <td>
                              <strong>{facility.name}</strong>
                              <span className="feature-id">
                                {facility.osm_type} / {facility.osm_id}
                              </span>
                            </td>

                            <td>
                              <span
                                className={`gis-category-tag ${facility.category}`}
                              >
                                {facility.category}
                              </span>
                            </td>

                            <td>
                              {facility.distance_km.toFixed(2)} km
                            </td>

                            <td>
                              {facility.address || "Not available"}
                            </td>

                            <td>
                              <button
                                className="map-focus-button"
                                onClick={() =>
                                  focusFacility(facility)
                                }
                              >
                                <MapPin size={15} />
                                Locate
                              </button>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                ) : (
                  <div className="gis-empty">
                    <div className="empty-icon">
                      <MapPin size={24} />
                    </div>

                    <strong>No geographic features loaded</strong>

                    <span>
                      Enter coordinates or use your current location,
                      then search nearby.
                    </span>
                  </div>
                )}

                {source && (
                  <p className="gis-attribution">
                    Source: {source}. {attribution}
                  </p>
                )}
              </section>
            </>
          )}

          {!["Overview", "GIS Explorer"].includes(activePage) && (
            <section className="module-placeholder panel">
              <div className="module-placeholder-icon">
                {activePage === "Projects" && (
                  <FolderKanban size={28} />
                )}
                {activePage === "Surveys" && (
                  <ClipboardList size={28} />
                )}
                {activePage === "Field Workers" && (
                  <Users size={28} />
                )}
                {activePage === "Analytics" && (
                  <BarChart3 size={28} />
                )}
                {activePage === "Settings" && (
                  <Settings size={28} />
                )}
              </div>

              <span className="section-kicker">
                WORKSPACE MODULE
              </span>

              <h1>{activePage}</h1>

              <p>
                This module's interface is being prepared. Your existing
                backend functionality will be connected in the next development stage.
              </p>

              <button
                className="primary-button"
                onClick={() => openPage("GIS Explorer")}
              >
                <MapIcon size={17} />
                Return to GIS Explorer
              </button>
            </section>
          )}

          <footer className="footer">
            <span>
              GeoField Intelligence · GIS Operations Platform
            </span>
            <span>Development Preview · v2.0</span>
          </footer>
        </div>
      </main>
    </div>
  );
}

function StatCard({
  title,
  value,
  caption,
  icon,
  color,
}: {
  title: string;
  value: string;
  caption: string;
  icon: React.ReactNode;
  color: string;
}) {
  return (
    <div className="stat-card">
      <div className={`stat-icon ${color}`}>{icon}</div>
      <span className="stat-title">{title}</span>
      <strong className="stat-value">{value}</strong>
      <span className="stat-caption">{caption}</span>
    </div>
  );
}

function QuickAction({
  icon,
  title,
  description,
  onClick,
}: {
  icon: React.ReactNode;
  title: string;
  description: string;
  onClick: () => void;
}) {
  return (
    <button className="quick-action" onClick={onClick}>
      <span className="quick-action-icon">{icon}</span>
      <span className="quick-action-copy">
        <strong>{title}</strong>
        <span>{description}</span>
      </span>
      <ChevronRight size={17} />
    </button>
  );
}

export default App;
