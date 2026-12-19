use std::fmt;

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum LqlError {
    SyntaxError(String),
    UnexpectedToken(String),
}

impl fmt::Display for LqlError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            LqlError::SyntaxError(msg) => write!(f, "LQL Syntax Error: {}", msg),
            LqlError::UnexpectedToken(tok) => write!(f, "LQL Unexpected Token: {}", tok),
        }
    }
}

impl std::error::Error for LqlError {}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct LqlQuery {
    pub distinct: bool,
    pub columns: Vec<String>,
    pub table: String,
    pub conditions: Option<String>,
}

pub struct LqlParser;

impl LqlParser {
    pub fn parse(query: &str) -> Result<LqlQuery, LqlError> {
        let trimmed = query.trim();
        if !trimmed.to_uppercase().starts_with("SELECT") {
            return Err(LqlError::SyntaxError("Query must start with SELECT".into()));
        }

        let remainder = trimmed[6..].trim_start();
        
        // Check for DISTINCT allowing any whitespace (space, tab, newline, carriage return)
        let mut distinct = false;
        let mut work_str = remainder;
        
        if work_str.to_uppercase().starts_with("DISTINCT") {
            // Ensure it's the whole word DISTINCT by checking the next character
            let after_distinct = &work_str[8..];
            if after_distinct.is_empty() || after_distinct.chars().next().map_or(false, |c| c.is_whitespace() || c == ',') {
                distinct = true;
                work_str = after_distinct.trim_start();
            }
        }

        // Find FROM clause case-insensitively, keeping track of indices
        let upper_work = work_str.to_uppercase();
        let from_idx = upper_work.find(" FROM ").or_else(|| {
            // Also handle cases where FROM might be preceded by whitespace/newlines/tabs
            let bytes = upper_work.as_bytes();
            for i in 0..bytes.len().saturating_sub(4) {
                if &bytes[i..i+4] == b"FROM" {
                    if i > 0 && bytes[i-1].is_ascii_whitespace() {
                        if i + 4 == bytes.len() || bytes[i+4].is_ascii_whitespace() {
                            return Some(i);
                        }
                    }
                }
            }
            None
        });

        let (columns_part, table_and_rest) = match from_idx {
            Some(idx) => (&work_str[..idx], &work_str[idx..]),
            None => return Err(LqlError::SyntaxError("Missing FROM clause in LQL query".into())),
        };

        let columns: Vec<String> = columns_part
            .split(',')
            .map(|s| s.trim().to_string())
            .filter(|s| !s.is_empty())
            .collect();

        if columns.is_empty() {
            return Err(LqlError::SyntaxError("No columns specified in LQL query".into()));
        }

        let table_remainder = table_and_rest.trim_start();
        // Remove 'FROM' prefix (case-insensitive)
        let table_remainder = if table_remainder.to_uppercase().starts_with("FROM") {
            table_remainder[4..].trim_start()
        } else {
            table_remainder
        };

        // Check for WHERE clause
        let upper_table_rem = table_remainder.to_uppercase();
        let where_idx = upper_table_rem.find(" WHERE ").or_else(|| {
            let bytes = upper_table_rem.as_bytes();
            for i in 0..bytes.len().saturating_sub(5) {
                if &bytes[i..i+5] == b"WHERE" {
                    if i > 0 && bytes[i-1].is_ascii_whitespace() {
                        if i + 5 == bytes.len() || bytes[i+5].is_ascii_whitespace() {
                            return Some(i);
                        }
                    }
                }
            }
            None
        });

        let (table, conditions) = match where_idx {
            Some(idx) => {
                let t = table_remainder[..idx].trim().to_string();
                let c = table_remainder[idx..].trim_start();
                let c = if c.to_uppercase().starts_with("WHERE") {
                    c[5..].trim().to_string()
                } else {
                    c.to_string()
                };
                (t, Some(c))
            }
            None => (table_remainder.trim().to_string(), None),
        };

        if table.is_empty() {
            return Err(LqlError::SyntaxError("Missing table name in LQL query".into()));
        }

        Ok(LqlQuery {
            distinct,
            columns,
            table,
            conditions,
        })
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_parse_distinct_normal() {
        let q = LqlParser::parse("SELECT DISTINCT id, name FROM users").unwrap();
        assert!(q.distinct);
        assert_eq!(q.columns, vec!["id", "name"]);
        assert_eq!(q.table, "users");
        assert_eq!(q.conditions, None);
    }

    #[test]
    fn test_parse_distinct_with_newline_and_tab() {
        let q = LqlParser::parse("SELECT\n\tDISTINCT\n\tid,\n\tname\nFROM users").unwrap();
        assert!(q.distinct);
        assert_eq!(q.columns, vec!["id", "name"]);
        assert_eq!(q.table, "users");
        assert_eq!(q.conditions, None);
    }
}