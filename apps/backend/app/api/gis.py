
import json
import urllib.error
import urllib.request

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database.session import get_db
from app.gis.spatial import (
    calculate_distance_meters,
    is_valid_coordinate
)
from app.models.survey import Survey


router = APIRouter(prefix="/gis", tags=["GIS"])

OVERPASS_URL = "https://overpass-api.de/api/interpreter"


# --------------------------------------------------
# EXISTING: SURVEYS AS GEOJSON
# --------------------------------------------------

@router.get("/surveys/geojson")
def get_surveys_geojson(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    surveys = db.query(Survey).filter(
        Survey.latitude.isnot(None),
        Survey.longitude.isnot(None)
    ).all()

    features = []

    for survey in surveys:
        if not is_valid_coordinate(
            survey.latitude,
            survey.longitude
        ):
            continue

        features.append({
            "type": "Feature",
            "geometry": {
                "type": "Point",
                "coordinates": [
                    survey.longitude,
                    survey.latitude
                ]
            },
            "properties": {
                "id": survey.id,
                "title": survey.title,
                "survey_type": survey.survey_type,
                "status": survey.status
            }
        })

    return {
        "type": "FeatureCollection",
        "features": features
    }


# --------------------------------------------------
# EXISTING: NEARBY SURVEY SEARCH
# --------------------------------------------------

@router.get("/nearby")
def find_nearby_surveys(
    latitude: float = Query(..., ge=-90, le=90),
    longitude: float = Query(..., ge=-180, le=180),
    radius_meters: float = Query(1000, gt=0, le=100000),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    surveys = db.query(Survey).filter(
        Survey.latitude.isnot(None),
        Survey.longitude.isnot(None)
    ).all()

    results = []

    for survey in surveys:
        if not is_valid_coordinate(
            survey.latitude,
            survey.longitude
        ):
            continue

        distance = calculate_distance_meters(
            latitude,
            longitude,
            survey.latitude,
            survey.longitude
        )

        if distance <= radius_meters:
            results.append({
                "survey_id": survey.id,
                "title": survey.title,
                "latitude": survey.latitude,
                "longitude": survey.longitude,
                "distance_meters": round(distance, 2)
            })

    results.sort(key=lambda item: item["distance_meters"])

    return {
        "search_center": {
            "latitude": latitude,
            "longitude": longitude
        },
        "radius_meters": radius_meters,
        "total": len(results),
        "results": results
    }


# --------------------------------------------------
# NEW: OPENSTREETMAP NEARBY FACILITY SEARCH
# --------------------------------------------------

@router.get("/nearby-facilities")
def find_nearby_facilities(
    latitude: float = Query(..., ge=-90, le=90),
    longitude: float = Query(..., ge=-180, le=180),
    radius_km: float = Query(5, gt=0, le=50),
    categories: list[str] = Query(
        ["hospital", "school", "road"]
    ),
    current_user=Depends(get_current_user)
):
    allowed_categories = {"hospital", "school", "road"}

    selected_categories = set(categories)

    if not selected_categories:
        raise HTTPException(
            status_code=400,
            detail="Select at least one facility category."
        )

    invalid_categories = selected_categories - allowed_categories

    if invalid_categories:
        raise HTTPException(
            status_code=400,
            detail="Unsupported categories: "
            + ", ".join(sorted(invalid_categories))
        )

    radius_meters = int(radius_km * 1000)

    # Build Overpass query from validated categories.
    query_parts = []

    if "hospital" in selected_categories:
        for element_type in ("node", "way", "relation"):
            query_parts.append(
                f'{element_type}(around:{radius_meters},'
                f'{latitude},{longitude})'
                '["amenity"~"^(hospital|clinic|doctors)$"];'
            )

    if "school" in selected_categories:
        for element_type in ("node", "way", "relation"):
            query_parts.append(
                f'{element_type}(around:{radius_meters},'
                f'{latitude},{longitude})'
                '["amenity"~"^(school|kindergarten)$"];'
            )

    if "road" in selected_categories:
        query_parts.append(
            f'way(around:{radius_meters},'
            f'{latitude},{longitude})["highway"];'
        )

    overpass_query = (
        "[out:json][timeout:25];\n"
        "(\n"
        + "\n".join(query_parts)
        + "\n);\n"
        "out center tags;"
    )

    request = urllib.request.Request(
        OVERPASS_URL,
        data=overpass_query.encode("utf-8"),
        headers={
            "Content-Type": "application/x-www-form-urlencoded",
            "User-Agent": "GeoFieldIntelligence/1.0"
        },
        method="POST"
    )

    try:
        with urllib.request.urlopen(request, timeout=35) as response:
            osm_data = json.loads(response.read().decode("utf-8"))

    except urllib.error.HTTPError as exc:
        raise HTTPException(
            status_code=502,
            detail=f"OpenStreetMap service returned HTTP {exc.code}."
        )

    except (urllib.error.URLError, TimeoutError):
        raise HTTPException(
            status_code=503,
            detail="Nearby map data is temporarily unavailable. Try again."
        )

    except (json.JSONDecodeError, UnicodeDecodeError):
        raise HTTPException(
            status_code=502,
            detail="The map service returned an invalid response."
        )

    results = []

    for element in osm_data.get("elements", []):
        tags = element.get("tags", {})

        amenity = tags.get("amenity")
        highway = tags.get("highway")

        if amenity in ("hospital", "clinic", "doctors"):
            category = "hospital"
        elif amenity in ("school", "kindergarten"):
            category = "school"
        elif highway:
            category = "road"
        else:
            continue

        if category not in selected_categories:
            continue

        # Nodes have direct coordinates.
        # Ways and relations may have a representative center.
        if element.get("type") == "node":
            item_latitude = element.get("lat")
            item_longitude = element.get("lon")
        else:
            center = element.get("center", {})
            item_latitude = center.get("lat")
            item_longitude = center.get("lon")

        if item_latitude is None or item_longitude is None:
            continue

        if not is_valid_coordinate(
            item_latitude,
            item_longitude
        ):
            continue

        distance = calculate_distance_meters(
            latitude,
            longitude,
            item_latitude,
            item_longitude
        )

        if distance > radius_meters:
            continue

        results.append({
            "osm_id": element.get("id"),
            "osm_type": element.get("type"),
            "name": tags.get("name", "Unnamed location"),
            "category": category,
            "latitude": item_latitude,
            "longitude": item_longitude,
            "distance_meters": round(distance, 2),
            "distance_km": round(distance / 1000, 3),
            "address": ", ".join(
                value for value in [
                    tags.get("addr:street"),
                    tags.get("addr:city")
                ] if value
            ),
            "tags": {
                key: tags[key]
                for key in ("amenity", "highway", "building")
                if key in tags
            }
        })

    results.sort(key=lambda item: item["distance_meters"])

    return {
        "search_center": {
            "latitude": latitude,
            "longitude": longitude
        },
        "radius_km": radius_km,
        "categories": sorted(selected_categories),
        "total": len(results),
        "category_counts": {
            category: sum(
                1 for item in results
                if item["category"] == category
            )
            for category in sorted(selected_categories)
        },
        "results": results,
        "source": "OpenStreetMap",
        "attribution": "© OpenStreetMap contributors"
    }
