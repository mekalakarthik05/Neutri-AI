"""
NutriAI Chatbot Service
Health coach using real user context — anti-hallucination design
Wraps ai_service.py with chat history management
"""
from .ai_service import generate_chat_response


def get_chat_reply(message: str, user_context: dict, history: list) -> str:
    """
    Get a contextual chat reply grounded in user's health data

    Args:
        message: User's message
        user_context: Dict with age, gender, goal, deficiencies, target_calories
        history: List of {role, content} dicts

    Returns:
        AI-generated response string
    """
    if not message or not message.strip():
        return "Please type a question about your nutrition or health plan."

    # Ensure context is populated
    if not user_context:
        user_context = {
            "age": "unknown",
            "gender": "unknown",
            "goal": "moderate",
            "deficiencies": [],
            "target_calories": 1850
        }

    return generate_chat_response(message, user_context, history or [])
