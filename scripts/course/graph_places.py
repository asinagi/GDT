"""Map canonical RDF facts to the existing remote course engine DTOs."""
from scripts.jsonld import graph_data as GD


def load_models(Place, ParkingLot):
    from scripts.course import recommender as R
    v = GD.load()
    places, lots = [], []
    for s in v.subjects(v.kg + "Place"):
        lat, lng = R.to_float(v.literal(s, GD.SC + "latitude")), R.to_float(v.literal(s, GD.SC + "longitude"))
        if not R.valid_coord(lat, lng):
            continue
        src, sid = s[len(v.base + "place/"):].split("/", 1)
        name, addr = str(v.literal(s, GD.SC + "name")), v.address(s)
        cat = str(v.literal(v.ref(s, v.kg + "category"), GD.SK + "prefLabel"))
        if src == "parking":
            features = v.refs(s, GD.SC + "amenityFeature")
            disabled = next((v.literal(f, GD.SC + "value", None) for f in features
                             if v.literal(f, GD.SC + "name") == "장애인전용주차구역"), None)
            capacity = next((R.to_float(v.literal(p, GD.SC + "value")) for p in v.refs(s, GD.SC + "additionalProperty")
                             if v.literal(p, GD.SC + "name") == "주차구획수"), None)
            lots.append(ParkingLot(sid, name, lat, lng, disabled, capacity))
            continue
        if cat in {"숙박", "여행코스", "행사/공연"}:
            continue
        food = src in {"foodservice", "barrierfree"} or cat in {"음식점", "카페/간식", "제과점"}
        prefix = {"tourapi": "tour", "foodservice": "food", "barrierfree": "bf"}[src]
        p = Place(id=prefix + ":" + sid, name=name, kind=R.KIND_FOOD if food else R.KIND_SPOT,
                  category=cat or "음식점", lat=lat, lng=lng, addr=addr,
                  source={"tourapi": "TourAPI", "foodservice": "Foodservice", "barrierfree": "무장애 음식점"}[src],
                  ui_id=v.place_id(s) if src != "barrierfree" else "")
        for a in v.refs(s, v.kg + "hasCondition"):
            condition, status = v.token(a, "conditionType"), v.token(a, "conditionStatus")
            if condition == "PET_ACCOMPANY":
                p.pet = True if status == "MET" else False if status == "NOT_MET" else None
            elif condition.startswith("ACCESSIBILITY."):
                if status not in {"NOT_COLLECTED", "NO_INFORMATION"}:
                    p.acc_has_data = True
                if status == "MET":
                    field = "acc_" + condition.split(".", 1)[1]
                    for prefix_, tag, weight, _ in R.ACC_FEATURES:
                        if prefix_ == field:
                            p.acc_score += weight
                            p.acc_tags.append(tag)
                            p.acc_parking |= field == "acc_parking"
        if src == "barrierfree":
            p.acc_has_data = True
            p.acc_tags.append("무장애 조사 대상(상세 미확인)")
        p.acc_score = min(p.acc_score, 1.0)
        places.append(p)
    return tuple(places), tuple(lots)


def festivals():
    from scripts.course import recommender as R
    v = GD.load()
    _, lots = R.load_places()
    out = []
    for s in v.subjects(GD.SC + "Event"):
        # Coordinates come from the place node of the same TourAPI record, found through provenance.
        # Since 2026-12-05 the graph also states event -> schema:location -> that same place node
        # (the place is typed schema:Place, never schema:Event), so both routes give one node.
        if not s.startswith(v.base + "event/"):
            continue
        source = v.ref(s, GD.PV + "wasDerivedFrom")
        location = source.replace(v.base + "source/", v.base + "place/", 1)
        lat, lng = R.to_float(v.literal(location, GD.SC + "latitude")), R.to_float(v.literal(location, GD.SC + "longitude"))
        if not R.valid_coord(lat, lng):
            continue
        cid = location.rsplit("/", 1)[1]
        name = str(v.literal(s, GD.SC + "name"))
        p = R.Place(id="fest:" + str(v.literal(s, GD.DC + "identifier")), name=name, kind="festival",
                    category="축제", lat=lat, lng=lng, addr=v.address(location))
        _, _, parking = R.score_parking(p, lots)
        # Period, description, venue and emoji are not in the graph: the only input was a UI mock-up,
        # not an official source (remediation 2026-12-04, ISS-01). The DTO keeps the keys, empty,
        # so the popup shows "기간 미확인" instead of an unverified date.
        out.append({"id": p.id, "content_id": cid, "name": name,
                    "emoji": "🎉", "start": "", "end": "", "venue": "", "addr": p.addr,
                    "desc": "", "schedule_status": "UNVERIFIED_NOT_PUBLISHED", "lat": lat, "lng": lng,
                    "parking": parking, "place_id": v.place_id(location)})
    return {"schema": "jdt-festivals-v1", "stay_minutes": R.FESTIVAL_STAY_MIN,
            "detour": R.CAR["detour"], "speed_kmh": R.CAR["speed_kmh"], "festivals": out}
