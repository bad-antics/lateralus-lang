from lateralus_lang.algorithms import is_palindrome

def test_palindrome_ignores_case():
    assert is_palindrome("LeVel")
    assert not is_palindrome("Lever")
    assert not is_palindrome("a a ")
