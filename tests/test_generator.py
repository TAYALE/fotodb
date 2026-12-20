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


def test_parse_ai_response_malformed_json_salvages_fields():
    text = '```json\n{"description": "Een hond in het park", "subjects": ["hond", "park"'  # truncated
    description, subjects = parse_ai_response(text)
    assert description == "Een hond in het park"
    assert subjects == ["hond", "park"]


def test_parse_ai_response_sanitizes_subjects():
    long_subject = "x" * 500
    text = '{"description": "d", "subjects": ["' + long_subject + '", "Hond", "hond", ""]}'
    _, subjects = parse_ai_response(text)
    assert subjects == ["x" * 100, "hond"]


def test_should_skip_description_raw_and_oversized(tmp_path):
    from src.fotodb.description.generator import should_skip_description
    raw = tmp_path / "photo.CR2"
    raw.write_bytes(b"x")
    assert should_skip_description(str(raw)) is True
    big = tmp_path / "big.jpg"
    big.write_bytes(b"x" * (21 * 1024 * 1024))
    assert should_skip_description(str(big)) is True
    small = tmp_path / "small.jpg"
    small.write_bytes(b"x" * 100)
    assert should_skip_description(str(small)) is False
