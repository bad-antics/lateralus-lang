// src/linter/dead_code.rs

use crate::ast::{Block, Expr, Stmt};
use crate::linter::{Lint, LintLevel, LintResult};

pub struct DeadCodeLinter {
    level: LintLevel,
}

impl DeadCodeLinter {
    pub fn new(level: LintLevel) -> Self {
        Self { level }
    }

    pub fn lint(&self, ast: &[Stmt]) -> LintResult {
        let mut linter = DeadCodeVisitor::new(self.level);
        linter.visit_block(ast);
        LintResult { lints: linter.lints }
    }
}

struct DeadCodeVisitor {
    level: LintLevel,
    lints: Vec<Lint>,
}

impl DeadCodeVisitor {
    fn new(level: LintLevel) -> Self {
        Self {
            level,
            lints: Vec::new(),
        }
    }

    /// Visits a block of statements. Returns `true` if the block unconditionally terminates
    /// (e.g., ends with a return, break, or continue), meaning any subsequent statements
    /// in the same scope are dead code.
    fn visit_block(&mut self, stmts: &[Stmt]) -> bool {
        let mut terminated = false;

        for stmt in stmts {
            if terminated {
                if self.level != LintLevel::Off {
                    self.lints.push(Lint {
                        message: "unreachable statement after return or termination".to_string(),
                        level: self.level,
                    });
                }
                // Once we flag the first unreachable statement in a block, we can stop
                // flagging subsequent ones to avoid cascading noise.
                break;
            }

            terminated = self.visit_stmt(stmt);
        }

        terminated
    }

    /// Visits a single statement. Returns `true` if the statement guarantees control flow termination.
    fn visit_stmt(&mut self, stmt: &Stmt) -> bool {
        match stmt {
            Stmt::Return(_) | Stmt::Break | Stmt::Continue => true,
            
            Stmt::Let { value, .. } | Stmt::Expr(value) => {
                self.visit_expr(value);
                false
            }

            Stmt::If { condition, then_branch, else_branch } => {
                self.visit_expr(condition);
                
                let then_terminates = self.visit_block(then_branch);
                
                let else_terminates = if let Some(else_stmts) = else_branch {
                    self.visit_block(else_stmts)
                } else {
                    false
                };

                // An if-else construct as a whole only terminates control flow
                // if BOTH the then branch AND the else branch terminate.
                // If there is no else branch, it never guarantees termination.
                then_terminates && else_terminates
            }

            Stmt::While { condition, body } => {
                self.visit_expr(condition);
                // Loops are generally not assumed to terminate statically unless
                // analysis proves otherwise, so we don't mark statements after a while loop
                // as dead code purely based on the loop body.
                self.visit_block(body);
                false
            }

            Stmt::Block(stmts) => self.visit_block(stmts),
        }
    }

    fn visit_expr(&mut self, _expr: &Expr) {
        // Expression traversal placeholder for call arguments, nested closures, etc.
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::ast::{Literal, BinaryOp};

    #[test]
    fn test_reachable_return_in_else() {
        // if true { return 1; } else { return 2; }
        // Both branches terminate, so code after the if-else is dead, but neither branch is dead.
        let ast = vec![
            Stmt::If {
                condition: Expr::Literal(Literal::Bool(true)),
                then_branch: vec![Stmt::Return(Some(Expr::Literal(Literal::Int(1))))],
                else_branch: Some(vec![Stmt::Return(Some(Expr::Literal(Literal::Int(2))))]),
            }
        ];

        let linter = DeadCodeLinter::new(LintLevel::Warn);
        let result = linter.lint(&ast);
        assert!(result.lints.is_empty(), "Expected no dead code lints in valid if-else return branches");
    }

    #[test]
    fn test_unreachable_statement_after_return() {
        let ast = vec![
            Stmt::Return(Some(Expr::Literal(Literal::Int(1)))),
            Stmt::Expr(Expr::Literal(Literal::Int(2))), // Should be flagged
        ];

        let linter = DeadCodeLinter::new(LintLevel::Warn);
        let result = linter.lint(&ast);
        assert_eq!(result.lints.len(), 1);
    }
}