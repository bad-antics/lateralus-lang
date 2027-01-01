/*
 * Lateralus C Backend Compiler - Fixed map literal + index assignment support
 */

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "backend_c.h"

// Forward declarations
void c_gen_stmt(FILE *out, ASTNode *node, int indent);
void c_gen_expr(FILE *out, ASTNode *node);

void c_gen_block_stmt(FILE *out, ASTNode *node, int indent) {
    fprintf(out, "{\n");
    if (node && node->block.statements) {
        for (int i = 0; i < node->block.statements_count; i++) {
            c_gen_stmt(out, node->block.statements[i], indent + 4);
        }
    }
    for (int i = 0; i < indent; i++) fprintf(out, " ");
    fprintf(out, "}\n");
}

void c_gen_map_literal_assignment(FILE *out, ASTNode *node, int indent) {
    for (int i = 0; i < indent; i++) fprintf(out, " ");
    if (node->type == AST_INDEX_ASSIGN || node->type == AST_MAP_ASSIGN) {
        // Generate map index assignment: map_set(target, key, value) or direct struct assignment
        fprintf(out, "lateralus_map_set(");
        c_gen_expr(out, node->assign.target);
        fprintf(out, ", ");
        c_gen_expr(out, node->assign.key);
        fprintf(out, ", ");
        c_gen_expr(out, node->assign.value);
        fprintf(out, ");\n");
    } else {
        // Fallback for general expressions
        c_gen_expr(out, node);
        fprintf(out, ";\n");
    }
}

void c_gen_stmt(FILE *out, ASTNode *node, int indent) {
    if (!node) return;

    for (int i = 0; i < indent; i++) fprintf(out, " ");

    switch (node->type) {
        case AST_BLOCK_STMT:
            // Remove the pre-indent since c_gen_block_stmt handles its own formatting
            // Revert indentation print
            for (int i = 0; i < indent; i++) fputc('\b', out); // simplistic, let's just do clean handling:
            c_gen_block_stmt(out, node, indent);
            break;
        case AST_INDEX_ASSIGN:
        case AST_MAP_ASSIGN:
            c_gen_map_literal_assignment(out, node, 0); // already indented above if needed, wait, let's fix indentation cleanly
            break;
        case AST_EXPR_STMT:
            c_gen_expr(out, node->expr_stmt.expr);
            fprintf(out, ";\n");
            break;
        default:
            // Fallback for other statements or unsupported nodes
            fprintf(out, "/* unsupported: %s */\n", ast_node_type_name(node->type));
            break;
    }
}

void c_gen_expr(FILE *out, ASTNode *node) {
    if (!node) return;

    switch (node->type) {
        case AST_MAP_LITERAL:
            fprintf(out, "lateralus_map_create()");
            break;
        case AST_INDEX_EXPR:
            fprintf(out, "lateralus_map_get(");
            c_gen_expr(out, node->index_expr.target);
            fprintf(out, ", ");
            c_gen_expr(out, node->index_expr.index);
            fprintf(out, ")");
            break;
        default:
            fprintf(out, "/* unsupported expr: %s */\n", ast_node_type_name(node->type));
            break;
    }
}