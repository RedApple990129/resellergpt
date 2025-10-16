"""
Utility functions for the multi-agent system.
"""


def extract_language_and_text(request: str):
    """Extract target language and text from a translation request

    Parses the user's request to identify:
    1. The text to be translated
    2. The target language for translation

    Handles various formats:
    - "translate X to Y"
    - "X in Y"
    - "X into Y"

    Args:
        request (str): The user's translation request

    Returns:
        tuple: (text_to_translate, target_language)
    """
    request = request.lower()

    to_patterns = [" to ", " in ", " into "]

    target_language = None
    text = request

    for pattern in to_patterns:
        if pattern in request:
            parts = request.split(pattern)
            if len(parts) == 2:
                target_language = parts[1].strip()
                text = parts[0].strip()
                break
    
    text = text.replace("translate", "").replace("say", "").strip()
    return text.strip(), target_language 