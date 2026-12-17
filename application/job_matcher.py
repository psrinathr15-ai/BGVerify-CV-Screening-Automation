def match_skills(candidate_skills, required_skills):

    # Convert skills to lowercase for comparison
    candidate_set = {
        skill.strip().lower()
        for skill in candidate_skills
    }

    required_set = {
        skill.strip().lower()
        for skill in required_skills
    }

    # Find matched skills
    matched_skills = candidate_set.intersection(required_set)

    # Find missing skills
    missing_skills = required_set - candidate_set

    # Calculate matching percentage
    if not required_set:
        match_percentage = 0
    else:
        match_percentage = round(
            (len(matched_skills) / len(required_set)) * 100,
            2
        )

    return {
        "matched_skills": sorted(matched_skills),
        "missing_skills": sorted(missing_skills),
        "total_required": len(required_set),
        "total_matched": len(matched_skills),
        "match_percentage": match_percentage
    }