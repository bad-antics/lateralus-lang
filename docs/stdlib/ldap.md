# Standard Library Tutorial: `stdlib.ldap`

The `stdlib.ldap` module provides a robust, pipeline-native interface for interacting with Lightweight Directory Access Protocol (LDAP) servers. It supports secure connections (LDAPS / StartTLS), directory searches, authentication (bind operations), entry modifications, and seamless integration with Lateralus error handling pipelines.

---

## 1. Overview & Installation

`stdlib.ldap` is part of the Lateralus standard library. You can import it in your Lateralus source files using the standard module import syntax:

```lateralus
use stdlib.ldap
```

---

## 2. Connecting to an LDAP Directory

To interact with an LDAP directory, you first establish a connection. Connections can be unencrypted, SSL/TLS encrypted (LDAPS), or upgraded using `StartTLS`.

### Example: Connecting and Binding

```lateralus
use stdlib.ldap

fn main() -> Result<(), LdapError> {
    // Establish a connection to the LDAP server
    let conn = ldap::connect("ldaps://ldap.corp.bad-antics.dev:636")
        |?> bind_or_fail("cn=admin,dc=bad-antics,dc=dev", "SuperSecretAdminPassword")?

    log_info("Successfully connected and bound to LDAP directory!")
    conn |> ldap::disconnect()
}
```

---

## 3. Searching the Directory

The `search` function queries the directory using an LDAP filter and base DN (Distinguished Name).

### Querying Users by Department

```lateralus
use stdlib.ldap

fn find_engineering_users() -> Result<List<LdapEntry>, LdapError> {
    let conn = ldap::connect("ldap://localhost:389")
        |?> ldap::bind("uid=readonly,ou=system,dc=bad-antics,dc=dev", "readonly_pass")?

    let results = conn |> ldap::search(
        base_dn: "ou=users,dc=bad-antics,dc=dev",
        scope: ldap::Scope::Subtree,
        filter: "(&(objectClass=inetOrgPerson)(department=Engineering))",
        attributes: ["uid", "cn", "mail", "telephoneNumber"]
    )

    conn |> ldap::disconnect()
    return Ok(results)
}
```

---

## 4. Pipeline Integration & Error Handling

Lateralus pipeline operators (`|>`, `|?>`) make chaining LDAP operations clean and concise. Using fallible pipelines (`|?>`), you can safely handle network partitions or invalid credentials.

```lateralus
use stdlib.ldap

fn authenticate_user(username: String, pass: String) -> Bool {
    let result = ldap::connect("ldaps://ldap.corp.bad-antics.dev:636")
        |?> ldap::bind("uid={username},ou=users,dc=bad-antics,dc=dev", pass)
        |?> ldap::disconnect()

    match result {
        Ok(_) => true,
        Err(e) => {
            log_warn("Authentication failed for {username}: {e}")
            false
        }
    }
}
```

---

## 5. Modifying Directory Entries

You can perform Create, Read, Update, and Delete (CRUD) operations on directory entries using modifier builders.

```lateralus
use stdlib.ldap

fn update_user_email(uid: String, new_email: String) -> Result<(), LdapError> {
    let conn = ldap::connect("ldap://localhost:389")
        |?> ldap::bind("cn=admin,dc=bad-antics,dc=dev", "admin_pass")?

    let user_dn = "uid={uid},ou=users,dc=bad-antics,dc=dev"

    let changes = ldap::ModList::new()
        |
```