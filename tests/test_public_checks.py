from src.validation.public_checks import EMAIL, IPV4, LOCAL_PATH


def test_local_path_pattern():
    assert LOCAL_PATH.search(r"C:\Users\someone\file.csv")
    assert LOCAL_PATH.search("D:/exports/data.json")
    assert LOCAL_PATH.search("/home/someone/data")
    assert not LOCAL_PATH.search("https://music.youtube.com/watch?v=abcdefghijk")
    assert not LOCAL_PATH.search("Song: Part 2")


def test_ip_and_email_patterns():
    assert IPV4.fullmatch("192.168.0.1")
    assert not IPV4.fullmatch("Update 1.23.45.67 notes")
    assert EMAIL.search("someone@example.com")
    assert not EMAIL.search("Song @ Night")
