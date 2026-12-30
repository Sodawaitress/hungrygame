const DATA = JSON.parse(document.getElementById('data').textContent);

const $ = (id) => document.getElementById(id);

const el = (tag, props = {}, ...children) => {
  const node = document.createElement(tag);
  for (const name in props)
    name in node ? (node[name] = props[name]) : node.setAttribute(name, props[name]);
  node.append(...children.flat(9).filter((child) => child != null && child !== false));
  return node;
};

const JOBS = DATA.companies.flatMap((company) =>
  company.roles.map((job) => ({ ...job, c: company })),
);
