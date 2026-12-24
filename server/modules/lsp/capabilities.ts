// What our editor can do, in the protocol's words. Servers shape their answers by it.
const markup = ["markdown", "plaintext"], link = { linkSupport: true };
export const capabilities = (pull: boolean) => ({
  general: { positionEncodings: ["utf-16"] },
  window: { workDoneProgress: true, showDocument: { support: false } },
  workspace: {
    applyEdit: true, configuration: true, workspaceFolders: true, didChangeConfiguration: { dynamicRegistration: true }, didChangeWatchedFiles: { dynamicRegistration: true, relativePatternSupport: false }, executeCommand: {}, symbol: {},
    workspaceEdit: { documentChanges: true, resourceOperations: ["create", "rename", "delete"] }, semanticTokens: { refreshSupport: true }, inlayHint: { refreshSupport: true }, foldingRange: { refreshSupport: true }, fileOperations: { willRename: true }, ...(pull ? { diagnostics: { refreshSupport: true } } : {}),
  },
  textDocument: {
    synchronization: { didSave: true },
    completion: { contextSupport: true, completionItem: { snippetSupport: true, commitCharactersSupport: true, documentationFormat: markup, deprecatedSupport: true, preselectSupport: true, insertReplaceSupport: true, labelDetailsSupport: true, tagSupport: { valueSet: [1] }, resolveSupport: { properties: ["documentation", "detail", "additionalTextEdits"] } }, completionList: { itemDefaults: ["commitCharacters", "editRange", "insertTextFormat", "insertTextMode", "data"] } },
    hover: { contentFormat: markup }, signatureHelp: { contextSupport: true, signatureInformation: { documentationFormat: markup, parameterInformation: { labelOffsetSupport: true }, activeParameterSupport: true } },
    definition: link, declaration: link, typeDefinition: link, implementation: link, references: {}, documentHighlight: {}, documentSymbol: { hierarchicalDocumentSymbolSupport: true, symbolKind: { valueSet: Array.from({ length: 26 }, (_, i) => i + 1) } },
    codeAction: { codeActionLiteralSupport: { codeActionKind: { valueSet: ["", "quickfix", "refactor", "refactor.extract", "refactor.inline", "refactor.rewrite", "source", "source.organizeImports", "source.fixAll"] } }, isPreferredSupport: true, disabledSupport: false, dataSupport: true, resolveSupport: { properties: ["edit"] } },
    formatting: {}, rangeFormatting: {}, onTypeFormatting: {}, rename: { prepareSupport: true, prepareSupportDefaultBehavior: 1 }, foldingRange: { lineFoldingOnly: true }, selectionRange: {}, linkedEditingRange: {},
    publishDiagnostics: { relatedInformation: true, versionSupport: true, codeDescriptionSupport: true, dataSupport: true, tagSupport: { valueSet: [1, 2] } }, ...(pull ? { diagnostic: {} } : {}),
    semanticTokens: { requests: { range: true, full: true }, formats: ["relative"], overlappingTokenSupport: false, multilineTokenSupport: false, augmentsSyntaxTokens: true, tokenTypes: ["namespace", "type", "class", "enum", "interface", "struct", "typeParameter", "parameter", "variable", "property", "enumMember", "event", "function", "method", "macro", "keyword", "modifier", "comment", "string", "number", "regexp", "operator", "decorator"], tokenModifiers: ["declaration", "definition", "readonly", "static", "deprecated", "abstract", "async", "modification", "documentation", "defaultLibrary"] },
    inlayHint: { resolveSupport: { properties: ["tooltip", "textEdits", "label.tooltip", "label.location"] } },
  },
});
