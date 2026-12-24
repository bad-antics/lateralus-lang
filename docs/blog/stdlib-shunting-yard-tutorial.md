# Stdlib Tutorial: Shunting-Yard and RPN Evaluation

`stdlib/shunting_yard.ltl` implements Edsger W. Dijkstra's
shunting-yard algorithm (1961): it parses an infix arithmetic
expression into postfix Reverse Polish Notation (RPN), which a
simple operand stack then evaluates in linear time. No recursion,
no syntax tree — one operator stack and one output list.

## Operator precedence

| Operator | Meaning        | Precedence | Associativity |
|----------|----------------|------------|---------------|
| `+` `-`  | add, subtract  | 1 (lowest) | left          |
| `*` `/`  | multiply, divide | 2        | left          |
| `^`      | exponentiate   | 3 (highest)| right         |

Higher-precedence operators bind tighter, so `3 + 4 * 2` groups as
`3 + (4 * 2)`. Parentheses override precedence entirely.

## Left vs right associativity

Associativity decides how a run of equal-precedence operators
groups. Subtraction and division are **left-associative**:
`10 - 4 - 2` means `(10 - 4) - 2 = 4`, so the RPN is
`10 4 - 2 -`. Exponentiation is **right-associative**:
`2 ^ 3 ^ 2` means `2 ^ (3 ^ 2) = 512`, so the RPN is
`2 3 2 ^ ^`.

In the algorithm this is one rule: when the incoming operator is
left-associative, pop operators of equal precedence off the stack
before pushing it; when it is right-associative (`^`), do not.

## Parentheses and the operator stack

Reading tokens left to right:

1. A number goes straight to the output.
2. An operator first pops every stacked operator that must run
   before it (higher precedence, or equal precedence when the
   incoming operator is left-associative), then is pushed.
3. `(` is pushed as a fence. `)` pops operators to the output
   until the matching `(` surfaces, then discards it.
4. At end of input, any remaining operators are flushed to the
   output in stack order.

## Evaluating the RPN

Postfix needs no precedence rules at all. Scan the RPN once: push
numbers; on an operator, pop the right operand, pop the left
operand, apply, push the result. The single value left on the
stack is the answer.

## Worked example

```text
infix:  ( 3 + 4 ) * 2
RPN:    3 4 + 2 *
value:  14
```

See `examples/shunting_yard_tutorial.ltl` for a runnable financial
formula calculator built on the module, and
`tests/stdlib_shunting_yard_tutorial.ltl` for the pinned golden
vectors (precedence, parentheses, associativity, nesting, and the
single-number boundary case).
