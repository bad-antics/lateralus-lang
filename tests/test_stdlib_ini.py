def test_string_substr():
    from lateralus_lang.compiler import Compiler, Target
    source = '''
    fn main() {
        let s = "hello world"
        let sub = substr(s, 0, 5)
        print(sub)
    }
    main()
    '''
    r = Compiler().compile_source(source, target=Target.PYTHON, filename="test_substr.ltl")
    assert r.ok


def test_ini_round_trip():