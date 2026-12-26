// Fixed implementation snippet for LQL field path evaluation
impl LqlParser {
    pub fn parse_field_path(&mut self) -> Result<FieldPath, LqlError> {
        let mut segments = Vec::new();
        loop {
            let ident = match self.peek_token() {
                Some(Token::Ident(name)) => {
                    self.next_token();
                    name
                }
                // Fix: Allow contextual keywords 'order' and 'group' to be valid field identifiers
                Some(Token::Keyword(kw)) if kw == "order" || kw == "group" => {
                    self.next_token();
                    kw.to_string()
                }
                _ => break,
            };
            segments.push(ident);

            if self.eat_token(Token::Dot) {
                continue;
            } else {
                break;
            }
        }
        if segments.is_empty() {
            return Err(LqlError::ExpectedFieldPath);
        }
        Ok(FieldPath { segments })
    }
}