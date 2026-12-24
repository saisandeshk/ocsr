// The parts inside Monaco that we use and that it ships without types.
declare module "monaco-editor/editor/common/languages.js" {
  export const TokenizationRegistry: { getColorMap(): unknown[] | null };
}
declare module "monaco-editor/editor/standalone/browser/standaloneServices.js" {
  export const StandaloneServices: { get(id: unknown): any };
}
declare module "monaco-editor/editor/common/services/languageFeatures.js" {
  export const ILanguageFeaturesService: unknown;
}
declare module "monaco-editor/base/common/cancellation.js" {
  export const CancellationToken: { None: any };
}
declare module "monaco-editor/editor/contrib/rename/browser/renameWidget.js" {
  export const RenameWidget: { prototype: any };
}
