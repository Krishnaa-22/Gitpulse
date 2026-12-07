from app.core.ast_analyzer import diff_ast
old_badges_code = '''
def generate_badges(features: dict) -> list:
    badges = []

    if features.get("domain_specialization", 0) > 0.8:
        badges.append("Domain Specialist")

    if features.get("consistency", 0) > 0.8:
        badges.append("Highly Consistent")

    if not badges:
        badges.append("Rising Developer")

    return badges
'''

new_badges_code = '''
def generate_badges(features: dict) -> list:
    """
    Takes the dictionary of developer features and returns a list of string badges.
    """
    badges = []

    # 1. Specialization Badge
    if features.get("domain_specialization", 0) > 0.8:
        badges.append("Domain Specialist")
    elif features.get("diversity", 0) > 1.5:
        badges.append("Polyglot Developer")

    # 2. Consistency Badge
    if features.get("consistency", 0) > 0.8:
        badges.append("Highly Consistent")

    # 3. Community / Collaboration Badge
    if features.get("footprint", 0) > 50:
        badges.append("Community Influencer")

    # 4. Engineering Practices Badge
    if features.get("ci_cd_adoption") == 1 and features.get("documentation") == 1:
        badges.append("DevOps & Doc Champion")

    # Fallback badge if none apply
    if not badges:
        badges.append("Rising Developer")

    return badges
'''

result = diff_ast(old_badges_code, new_badges_code)

print("ADDED:")
for item in result["added"]:
    print(f"  - {item['qualified_name']} (lines {item['start_line']}-{item['end_line']})")

print("\nREMOVED:")
for item in result["removed"]:
    print(f"  - {item['qualified_name']}")

print("\nMODIFIED:")
for item in result["modified"]:
    print(f"  - {item['qualified_name']} (lines {item['start_line']}-{item['end_line']})")