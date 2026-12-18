from src.fotodb.description.generator import parse_ai_response


def test_parse_ai_response_json():
    text = '{"description": "Een hond rent over het strand", "subjects": ["Hond", "Strand", "Eiffeltoren"]}'
    description, subjects = parse_ai_response(text)
    assert description == "Een hond rent over het strand"
    assert subjects == ["hond", "strand", "eiffeltoren"]


def test_parse_ai_response_with_code_fence():
    text = '```json\n{"description": "Een kerk", "subjects": ["Kerk"]}```'
    description, subjects = parse_ai_response(text)
    assert description == "Een kerk"
    assert subjects == ["kerk"]


def test_parse_ai_response_fallback_plain_text():
    description, subjects = parse_ai_response("Gewoon platte tekst")
    assert description == "Gewoon platte tekst"
    assert subjects == []
