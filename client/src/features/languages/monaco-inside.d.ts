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
