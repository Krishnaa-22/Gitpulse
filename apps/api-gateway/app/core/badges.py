def generate_badges(features: dict) -> list[str]:
    badges: list[str] = []
    specialization = float(features.get("domain_specialization", 0) or 0)
    diversity = float(features.get("diversity", 0) or 0)
    consistency = float(features.get("consistency", 0) or 0)
    footprint = float(features.get("footprint", 0) or 0)
    if specialization >= 75:
        badges.append("Domain Specialist")
    if diversity >= 72:
        badges.append("Polyglot Developer")
    if consistency >= 75:
        badges.append("Highly Consistent")
    if footprint >= 65:
        badges.append("Collaboration Contributor")
    if features.get("ci_cd_adoption") and features.get("documentation"):
        badges.append("DevOps & Documentation Champion")
    return badges[:4] or ["Rising Developer"]
