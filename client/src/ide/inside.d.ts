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
declare module "monaco-editor/platform/instantiation/common/instantiation.js" {
  export const IInstantiationService: unknown;
}
declare module "monaco-editor/platform/hover/browser/hover.js" {
  export const WorkbenchHoverDelegate: unknown;
}
declare module "monaco-editor/base/browser/ui/hover/hoverDelegateFactory.js" {
  export function setHoverDelegateFactory(make: (place: string, instantHover: boolean) => unknown): void;
}
declare module "monaco-editor/base/common/cancellation.js" {
  export const CancellationToken: { None: any };
}
declare module "monaco-editor/editor/contrib/rename/browser/renameWidget.js" {
  export const RenameWidget: { prototype: any };
}
declare module "monaco-editor/editor/contrib/suggest/browser/completionModel.js" {
  export const CompletionModel: any;
}
declare module "monaco-editor/editor/contrib/suggest/browser/suggestAlternatives.js" {
  export const SuggestAlternatives: any;
}
declare module "monaco-editor/editor/contrib/suggest/browser/suggestController.js" {
  export const SuggestController: { prototype: any };
}
declare module "monaco-editor/editor/contrib/suggest/browser/suggestWidget.js" {
  export const SuggestWidget: { prototype: any };
}
declare module "monaco-editor/editor/contrib/suggest/browser/suggestWidgetDetails.js" {
  export const SuggestDetailsWidget: any;
}
declare module "monaco-editor/editor/contrib/suggest/browser/wordDistance.js" {
  export const WordDistance: any;
}
declare module "monaco-editor/editor/browser/controller/mouseHandler.js" {
  export const MouseHandler: { prototype: any };
}
declare module "monaco-editor/base/common/errors.js" {
  export const CancellationError: new () => Error;
}
declare module "monaco-editor/editor/contrib/hover/browser/contentHoverWidget.js" {
  export const ContentHoverWidget: any;
}
declare module "monaco-editor/base/browser/dom.js" {
  export const Dimension: any;
}
