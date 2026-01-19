from flask import Flask, request, jsonify, send_from_directory
from funda import Funda
import os

app = Flask(__name__, static_folder=".")


@app.route("/")
def index():
    return send_from_directory(".", "index.html")


@app.route("/.netlify/functions/search", methods=["POST", "OPTIONS"])
@app.route("/api/search", methods=["POST", "OPTIONS"])
def search():
    if request.method == "OPTIONS":
        return "", 200

    body = request.get_json() or {}

    city = body.get("city", "haarlem")
    max_price = int(body.get("maxPrice", 2500))
    min_bedrooms = int(body.get("minBedrooms", 2))
    min_area = int(body.get("minArea", 55))
    property_type = body.get("propertyType", "apartment")

    try:
        f = Funda()
        obj_types = ["apartment", "house"] if property_type == "all" else [property_type]

        results = f.search_listing(
            location=city,
            offering_type="rent",
            object_type=obj_types,
            price_max=max_price,
        )

        listings = []
        for item in results:
            d = item.to_dict() if hasattr(item, "to_dict") else dict(item)
            bedrooms = d.get("bedrooms") or 0
            area = d.get("living_area") or 0

            if bedrooms < min_bedrooms or area < min_area:
                continue

            global_id = d.get("global_id") or d.get("globalId")
            listings.append({
                "title": d.get("title"),
                "city": d.get("city") or "",
                "price": d.get("price"),
                "living_area": area,
                "bedrooms": bedrooms,
                "energy_label": d.get("energy_label"),
                "has_balcony": d.get("has_balcony", False),
                "has_garden": d.get("has_garden", False),
                "global_id": global_id,
                "url": None
            })

        for listing in listings[:20]:
            gid = listing.get("global_id")
            if gid:
                try:
                    detail = f.get_listing(gid)
                    dd = detail.to_dict() if hasattr(detail, "to_dict") else dict(detail)
                    listing["url"] = dd.get("url") or dd.get("share_url")
                except:
                    pass

        return jsonify({"listings": listings, "total": len(listings), "city": city})

    except Exception as e:
        return jsonify({"error": str(e), "listings": []}), 500


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    app.run(host="0.0.0.0", port=port)
