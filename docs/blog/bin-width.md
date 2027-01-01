# Why a fifth warehouse bin changes every row

A scanner sends eight bin labels in order: B, A, B, C, D, A, D, B.
A ninth scan arrives. If it says B, the existing two-bit codes still work.
If it says E, even the first scan needs a wider slot in a single fixed-width batch.
How much does that one new label cost?

## Try the experiment

From the Lateralus checkout root, run `python tests/check_bin_width.py`.
The runner joins the actual stdlib/dict_encoding.ltl source with the example
in a temporary file and uses the Python backend. It checks every output line.

~~~ltl
let bins = ["B", "A", "B", "C", "D", "A", "D", "B"]
let four = encode(bins)
let five = encode(bins + ["E"])
print(four["dictionary"])
print(four["indices"])
print(index_bit_width(four))
print(index_bit_width(five))
print(decode(five))
print(index_bit_width(encode([])))
print(index_bit_width(encode(["A", "A"])))
~~~

## Read the codes

The first label encountered gets code zero, so B comes before A in the
dictionary. The third scan repeats B and reuses zero. The exact output is:

~~~text
['B', 'A', 'C', 'D']
[0, 1, 0, 2, 3, 1, 3, 0]
2
3
['B', 'A', 'B', 'C', 'D', 'A', 'D', 'B', 'E']
1
1
~~~

The fifth line is the decoded nine-scan batch. Check that the repeated
labels survived in their original positions. The final two lines show
the module's minimum width of one bit for empty and single-label inputs.

## Count the bits

Four labels use codes 00, 01, 10 and 11. E gets code 4, written 100 in
binary. That third digit changes the width for the entire batch.

| Batch | Rows | Distinct labels | Bits per index | Index bits |
| --- | ---: | ---: | ---: | ---: |
| Original | 8 | 4 | 2 | 16 |
| Append B | 9 | 4 | 2 | 18 |
| Append E | 9 | 5 | 3 | 27 |

For the same nine rows, introducing E costs nine extra index bits compared
with repeating B. These are theoretical packed payloads. The module returns
lists and estimates width. It does not pack the indices or count dictionary
storage, padding or headers.

Try replacing E with B. Predict the fourth and fifth output lines before
running again. The check deliberately reports the changed vector. Restore E
to return to the passing case.

