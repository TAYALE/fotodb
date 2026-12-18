from src.fotodb.cli import ascii_bar


def test_ascii_bar():
    assert ascii_bar(0, 10) == "[" + "-" * 30 + "]"
    assert ascii_bar(5, 10) == "[" + "#" * 15 + "-" * 15 + "]"
    assert ascii_bar(10, 10) == "[" + "#" * 30 + "]"
    assert ascii_bar(99, 10) == "[" + "#" * 30 + "]"
    assert ascii_bar(0, 0) == "[" + "-" * 30 + "]"
    assert len(ascii_bar(3, 7)) == 32
