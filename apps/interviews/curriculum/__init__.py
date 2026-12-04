from .genai_part1 import GENAI_PART1_TOPICS
from .genai_part2 import GENAI_PART2_TOPICS
from .backend_stack import BACKEND_STACK_TOPICS
from .sde2_design_dsa import SDE2_DESIGN_DSA_TOPICS

TRACK_META = {
    "genai": {
        "key": "genai",
        "title": "GenAI, RAG & Agentic AI (11-Step Journey)",
        "short_title": "GenAI / RAG / Agents",
        "color": "indigo",
    },
    "backend": {
        "key": "backend",
        "title": "5 YOE Python Backend, Distributed Async, DB & AWS",
        "short_title": "Python / Django / Kafka / AWS",
        "color": "emerald",
    },
    "design_dsa": {
        "key": "design_dsa",
        "title": "SDE-2 System Design (HLD/LLD) & Top 15 DSA Patterns",
        "short_title": "HLD / LLD / DSA",
        "color": "amber",
    },
}

ALL_ROADMAP_TOPICS = (
    GENAI_PART1_TOPICS
    + GENAI_PART2_TOPICS
    + BACKEND_STACK_TOPICS
    + SDE2_DESIGN_DSA_TOPICS
)

TOPICS_BY_SLUG = {t["slug"]: t for t in ALL_ROADMAP_TOPICS}
