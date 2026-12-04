# Build a GraphQL query without splicing strings

Suppose a book catalog has a field named `title`, but your client calls it `label`. The GraphQL standard library can construct a document that requests the title under the client's name. It also keeps the book ID as a variable, so the same document can serve many books.

Start with `new_query("FindBook")`. Call `add_variable(op, "id", "ID!", "")` to declare a required ID with no default. The declaration takes the name without its dollar sign. When you reference it in an argument, pass the GraphQL expression `"$id"` to `set_arg`. Quoting it *inside* the expression would send a string literal to the server.

Create the parent with `field("book")`. Use `field_as("title", "label")` for its child. The function takes the schema field first, then the response alias. Attach the child to the book field and the book field to the operation with `add_child`. Finally, `render(op)` returns the query as text. Building this document requires no endpoint or credentials.

## Run and check the example

From the repository root, combine the library with the [example](../../examples/graphql_query.ltl) in a temporary directory, then compare stdout with this pinned vector. The command uses the compiler from the checkout and needs Python 3.10 or later.

```sh
work=$(mktemp -d)
cat stdlib/graphql.ltl examples/graphql_query.ltl > "$work/query.ltl"
PYTHONPATH="$PWD" python3 -m lateralus_lang run "$work/query.ltl" > "$work/actual"
cat > "$work/expected" <<'QUERY'
query FindBook($id: ID!) {
  book(id: $id) {
    label: title
  }
}
QUERY
diff -u "$work/expected" "$work/actual"
```

A successful comparison produces no output. To send this document later, supply a variables object such as `{"id":"42"}` alongside the query. The nested result will be available at `data.book.label`.
