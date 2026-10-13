import MarkdownIt from "markdown-it";

const md = new MarkdownIt({
  html: false,
  linkify: true,
  breaks: true,
});

const defaultTableOpen =
  md.renderer.rules.table_open ??
  ((tokens, idx, options, _env, self) => self.renderToken(tokens, idx, options));
const defaultTableClose =
  md.renderer.rules.table_close ??
  ((tokens, idx, options, _env, self) => self.renderToken(tokens, idx, options));

md.renderer.rules.table_open = (tokens, idx, options, env, self) => {
  return `<div class="agent-markdown__table-wrap">${defaultTableOpen(tokens, idx, options, env, self)}`;
};

md.renderer.rules.table_close = (tokens, idx, options, env, self) => {
  return `${defaultTableClose(tokens, idx, options, env, self)}</div>`;
};

export function renderMarkdown(content: string) {
  if (!content) return "";
  return md.render(content);
}
