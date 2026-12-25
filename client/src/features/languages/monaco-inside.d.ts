// Parts of Monaco that have no types of their own.
declare module "monaco-editor/editor/standalone/browser/standaloneServices.js" {
  export const StandaloneServices: { get(service: any): any };
}
declare module "monaco-editor/editor/browser/services/bulkEditService.js" {
  export const IBulkEditService: any;
}
declare module "monaco-editor/editor/common/services/resolverService.js" {
  export const ITextModelService: any;
}
declare module "monaco-editor/platform/markdown/browser/markdownRenderer.js" {
  export const MarkdownRendererService: { prototype: any };
}
declare module "monaco-editor/platform/storage/common/storage.js" {
  export const IStorageService: any;
}
