FREE_MODELS = [
    {
        "id": "gemini:gemini-3.5-flash-lite",
        "name": "Gemini 3.5 Flash-Lite",
        "provider": "Google AI",
        "description": "Fast everyday assistance",
        "accent": "#4385f5",
        "free": True,
    },
    {
        "id": "openrouter:deepseek/deepseek-r1:free",
        "name": "DeepSeek R1",
        "provider": "OpenRouter",
        "description": "Reasoning and problem solving",
        "accent": "#4776e6",
        "free": True,
    },
    {
        "id": "openrouter:openrouter/free",
        "name": "OpenRouter Free",
        "provider": "OpenRouter",
        "description": "A free model selected automatically",
        "accent": "#2b9a85",
        "free": True,
    },
]

PAID_MODELS = [
    {"id": "locked:gpt", "name": "GPT advanced", "provider": "OpenAI", "description": "Advanced writing and analysis", "accent": "#188b76"},
    {"id": "locked:claude", "name": "Claude Sonnet", "provider": "Anthropic", "description": "Long-form writing and coding", "accent": "#d97745"},
    {"id": "locked:gemini-pro", "name": "Gemini Pro", "provider": "Google", "description": "Advanced multimodal tasks", "accent": "#4385f5"},
]

def get_model(model_id):
    for model in FREE_MODELS:
        if model["id"] == model_id:
            return model
    return None
