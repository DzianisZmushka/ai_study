import {EditorView, basicSetup} from "codemirror";
import {keymap} from "@codemirror/view";
import {indentWithTab} from "@codemirror/commands";
import {indentUnit, HighlightStyle, syntaxHighlighting} from "@codemirror/language";
import {python} from "@codemirror/lang-python";
import {tags as t} from "@lezer/highlight";
const hl = HighlightStyle.define([
  {tag:[t.keyword,t.operatorKeyword,t.modifier],color:"var(--hl-kw)"},
  {tag:[t.string,t.special(t.string)],color:"var(--hl-str)"},
  {tag:[t.number,t.bool,t.null],color:"var(--hl-num)"},
  {tag:t.comment,color:"var(--hl-com)"},
  {tag:[t.function(t.variableName),t.function(t.definition(t.variableName)),t.definition(t.className)],color:"var(--hl-fn)"},
]);
export function createEditor(parent, doc, onChange){
  const view = new EditorView({parent, doc, extensions:[
    basicSetup, python(), indentUnit.of("    "), keymap.of([indentWithTab]), syntaxHighlighting(hl),
    EditorView.contentAttributes.of({"aria-label":"Редактор кода"}),
    EditorView.updateListener.of(u=>{ if(u.docChanged) onChange(u.state.doc.toString()); })]});
  // The page is built off-screen and fonts load late: measure again when either changes.
  new ResizeObserver(()=>view.requestMeasure()).observe(parent);
  document.fonts?.addEventListener("loadingdone",()=>view.requestMeasure());
  document.fonts?.ready.then(()=>view.requestMeasure());
  return {get:()=>view.state.doc.toString(), set:s=>view.dispatch({changes:{from:0,to:view.state.doc.length,insert:s}})};
}
