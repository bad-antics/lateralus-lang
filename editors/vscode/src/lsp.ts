// editors/vscode/src/lsp.ts

import * as vscode from 'vscode';

/**
 * Computes the correct UTF-16 code unit offset or handles non-BMP characters properly
 * for LSP hover positioning.
 */
export function getCorrectedCharacterOffset(lineText: string, character: number): number {
    let codeUnitCount = 0;
    let charIndex = 0;

    for (const char of lineText) {
        if (charIndex >= character) {
            break;
        }
        codeUnitCount += char.length;
        charIndex++;
    }

    return codeUnitCount;
}

export class LateralusHoverProvider implements vscode.HoverProvider {
    public provideHover(
        document: vscode.TextDocument,
        position: vscode.Position,
        token: vscode.CancellationToken
    ): vscode.ProviderResult<vscode.Hover> {
        const line = document.lineAt(position.line);
        const lineText = line.text;
        
        // Ensure non-BMP characters on the same line do not throw off offset indexing
        const correctedCharacter = getCorrectedCharacterOffset(lineText, position.character);
        
        // Extract token or check signature context using the safe offset
        const wordRange = document.getWordRangeAtPosition(new vscode.Position(position.line, correctedCharacter));
        if (!wordRange) {
            return null;
        }

        const word = document.getText(wordRange);

        // Lookup built-in signatures
        const builtinSignature = this.lookupBuiltinSignature(word);
        if (builtinSignature) {
            return new vscode.Hover(new vscode.MarkdownString(builtinSignature));
        }

        return null;
    }

    private lookupBuiltinSignature(name: string): string | null {
        const signatures: Record<string, string> = {
            'print': '`fn print(val: any) -> void`\n\nPrints a value to standard output.',
            'len': '`fn len<T>(collection: list[T]) -> int`\n\nReturns the number of elements in the collection.',
            'map': '`fn map<T, U>(self: list[T], f: fn(T) -> U) -> list[U]`\n\nTransforms list elements using a mapping function.',
        };
        return signatures[name] || null;
    }
}