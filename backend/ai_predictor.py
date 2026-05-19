from datetime import datetime
def _age_in_months(dob_str_or_date):
    try:
        if isinstance(dob_str_or_date, str):
            dob = datetime.strptime(dob_str_or_date.split("T")[0], "%Y-%m-%d").date()
        else:
            dob = dob_str_or_date
        today = datetime.now().date()
        months = (today.year - dob.year) * 12 + (today.month - dob.month)
        if today.day < dob.day:
            months -= 1
        return max(0, months)
    except Exception:
        return None

def predict_risks(child_record):
    """
    Heuristic-based prediction of child health risks and suggestions.

    Input: `child_record` is a dict with keys commonly returned by the app's child queries
    (for example: 'dob', 'weight', 'height', 'growth_status', 'health_notes',
    'vaccination_status', 'missed_count', 'overdue_count', 'hemoglobin', 'temperature').

    Output: dict with 'risks' (list) and 'summary' (string).
    This is intentionally rule-based and conservative (no external ML deps).
    """
    risks = []
    notes = []

    dob = child_record.get("dob")
    age_months = _age_in_months(dob)

    # Basic vitals
    weight = None
    height = None
    try:
        weight = float(child_record.get("weight")) if child_record.get("weight") not in (None, "") else None
    except Exception:
        weight = None
    try:
        height = float(child_record.get("height")) if child_record.get("height") not in (None, "") else None
    except Exception:
        height = None

    # Compute BMI when possible (height in cm expected)
    bmi = None
    if weight and height and height > 0:
        try:
            h_m = height / 100.0
            bmi = round(weight / (h_m * h_m), 2)
        except Exception:
            bmi = None

    # Use growth_status if present (prefer clinician-labelled status)
    gstatus = (child_record.get("growth_status") or "").lower()
    if gstatus:
        if "under" in gstatus or "wast" in gstatus:
            risks.append({
                "name": "Growth / Underweight",
                "confidence": "high",
                "reason": f"Recorded growth status: {child_record.get('growth_status')}",
                "advice": "Assess feeding practices, counsel caregiver on nutrient-dense foods, and refer to nutrition services if needed. Schedule close monthly follow-up."
            })
        elif "stunt" in gstatus:
            risks.append({
                "name": "Stunting / Chronic undernutrition",
                "confidence": "high",
                "reason": f"Recorded growth status: {child_record.get('growth_status')}",
                "advice": "Investigate chronic causes, ensure dietary diversity, and refer for developmental assessment and nutrition support."
            })

    # Heuristic BMI-based check (low confidence because age-specific charts are not used)
    if bmi is not None and not any(r['name'].startswith('Growth') for r in risks):
        if age_months is not None and age_months >= 6:
            # Simple heuristic thresholds for children (very conservative)
            if bmi < 13.5:
                risks.append({
                    "name": "Possible Underweight / Low BMI",
                    "confidence": "low",
                    "reason": f"BMI={bmi}",
                    "advice": "Repeat measurements, counsel on feeding, and record monthly growth. Use WHO growth charts for definitive assessment."
                })
        else:
            # For infants <6mo, low weight for age check (very rough)
            if weight is not None and age_months is not None:
                expected_min = 2.5 + 0.2 * age_months  # rough lower bound
                if weight < expected_min:
                    risks.append({
                        "name": "Low weight for age (infant)",
                        "confidence": "low",
                        "reason": f"weight={weight}kg, age={age_months}mo",
                        "advice": "Confirm breastfeeding adequacy, evaluate for infections, and refer for nutrition support."
                    })

    # Hemoglobin / anemia risk
    hgb = None
    try:
        hgb = float(child_record.get("hemoglobin")) if child_record.get("hemoglobin") not in (None, "") else None
    except Exception:
        hgb = None
    if hgb is not None:
        if hgb < 11.0:
            risks.append({
                "name": "Anemia",
                "confidence": "high",
                "reason": f"Hemoglobin={hgb} g/dL",
                "advice": "Assess for nutritional iron deficiency, deworming where appropriate, counsel on iron-rich foods, consider iron supplementation and follow-up testing per local guidelines."
            })

    # Fever / acute infection
    try:
        temp = float(child_record.get("temperature")) if child_record.get("temperature") not in (None, "") else None
    except Exception:
        temp = None
    if temp is not None and temp >= 37.8:
        risks.append({
            "name": "Possible Fever / Infection",
            "confidence": "high",
            "reason": f"Temperature={temp}°C",
            "advice": "Assess for source of infection, manage per IMNCI/local protocols, and advise caregivers about danger signs and when to seek urgent care."
        })

    # Immunization gap risks
    v_status = (child_record.get("vaccination_status") or "").lower()
    missed = int(child_record.get("missed_count") or 0)
    overdue = int(child_record.get("overdue_count") or 0)
    if v_status in ("missed",) or missed > 0 or overdue >= 1:
        risks.append({
            "name": "Incomplete / Missed Immunizations",
            "confidence": "high",
            "reason": f"missed={missed}, overdue={overdue}",
            "advice": "Prioritize catching up on missed vaccines as per schedule. Counsel caregivers and arrange outreach or appointment at the nearest facility."
        })

    # If no risks found, return a low-risk summary
    if not risks:
        summary = "No immediate high-risk flags detected by the heuristic predictor. Continue routine monitoring and follow-up."
    else:
        summary = f"{len(risks)} potential risk(s) identified (heuristic). Review clinically."

    # Add optional aggregated notes
    if child_record.get("health_notes"):
        notes.append(str(child_record.get("health_notes")))

    return {
        "summary": summary,
        "risks": risks,
        "notes": notes,
        "age_months": age_months,
        "bmi": bmi
    }
