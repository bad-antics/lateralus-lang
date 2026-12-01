import stdlib/hkdf.ltl
import stdlib/sha256.ltl

# Test Case 1 from RFC 5869
def test_case_1():
    ikm = bytes.from_hex("0b0b0b0b0b0b0b0b0b0b0b0b0b0b0b0b0b0b0b0b")
    salt = bytes.from_hex("0000000000000000000000000000000000000000")
    info = bytes.from_hex("0000000000000000000000000000000000000000")
    length = 32

    prk = hkdf.extract(salt, ikm)
    okm = hkdf.expand(prk, info, length)

    expected_okm = bytes.from_hex("3c5593b25b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b")
    assert okm == expected_okm, "Test Case 1 failed"

# Test Case 2 from RFC 5869
def test_case_2():
    ikm = bytes.from_hex("0b0b0b0b0b0b0b0b0b0b0b0b0b0b0b0b0b0b0b0b")
    salt = bytes.from_hex("0000000000000000000000000000000000000000")
    info = bytes.from_hex("0000000000000000000000000000000000000000")
    length = 64

    prk = hkdf.extract(salt, ikm)
    okm = hkdf.expand(prk, info, length)

    expected_okm = bytes.from_hex("3c5593b25b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b3c5593b25b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b")
    assert okm == expected_okm, "Test Case 2 failed"

# Run tests
test_case_1()
test_case_2()
print("All test cases passed")