import json
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods

from apps.interviews.curriculum import ALL_ROADMAP_TOPICS, TOPICS_BY_SLUG, TRACK_META
from apps.interviews.models import RoadmapTopicProgress


def _compute_progress_stats(user):
    progress_rows = RoadmapTopicProgress.objects.filter(user=user)
    progress_map = {
        row.topic_slug: {"status": row.status, "personal_note": row.personal_note}
        for row in progress_rows
    }

    total_count = len(ALL_ROADMAP_TOPICS)
    mastered_count = sum(1 for t in ALL_ROADMAP_TOPICS if progress_map.get(t["slug"], {}).get("status") == "MASTERED")
    revise_count = sum(1 for t in ALL_ROADMAP_TOPICS if progress_map.get(t["slug"], {}).get("status") == "REVISE")

    return {
        "progress_map": progress_map,
        "total_count": total_count,
        "mastered_count": mastered_count,
        "revise_count": revise_count,
        "progress_pct": round((mastered_count / total_count * 100), 1) if total_count else 0,
    }


@login_required
def roadmap_hub(request):
    stats = _compute_progress_stats(request.user)
    progress_map = stats["progress_map"]

    topics_enriched = []
    for t in ALL_ROADMAP_TOPICS:
        p = progress_map.get(t["slug"], {})
        enriched = dict(t)
        enriched["user_status"] = p.get("status", "NOT_STARTED")
        enriched["personal_note"] = p.get("personal_note", "")
        topics_enriched.append(enriched)

    context = {
        "tracks": list(TRACK_META.values()),
        "topics_json": json.dumps(topics_enriched),
        "total_count": stats["total_count"],
        "mastered_count": stats["mastered_count"],
        "revise_count": stats["revise_count"],
        "progress_pct": stats["progress_pct"],
    }
    return render(request, "interviews/roadmap.html", context)


@login_required
@require_http_methods(["POST"])
def api_roadmap_progress(request):
    try:
        body = json.loads(request.body.decode("utf-8"))
    except Exception:
        return JsonResponse({"error": "Invalid JSON"}, status=400)

    slug = body.get("topic_slug", "")
    if slug not in TOPICS_BY_SLUG:
        return JsonResponse({"error": "Unknown topic slug"}, status=404)

    status = body.get("status", "NOT_STARTED")
    if status not in dict(RoadmapTopicProgress.StatusChoices.choices):
        status = "NOT_STARTED"

    obj, _ = RoadmapTopicProgress.objects.get_or_create(user=request.user, topic_slug=slug)
    obj.status = status
    if "personal_note" in body:
        obj.personal_note = body.get("personal_note", "")
    obj.save()

    stats = _compute_progress_stats(request.user)
    return JsonResponse({
        "topic_slug": slug,
        "status": obj.status,
        "personal_note": obj.personal_note,
        "total_count": stats["total_count"],
        "mastered_count": stats["mastered_count"],
        "revise_count": stats["revise_count"],
        "progress_pct": stats["progress_pct"],
    })
