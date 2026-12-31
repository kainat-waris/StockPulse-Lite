// FastAPI and React exchange data as JSON. All pages share this helper.
export const BASE = import.meta.env.VITE_API_URL || "http://localhost:8000";
export function url(path, params = {}) {
  const query = new URLSearchParams(Object.entries(params).filter(([,v]) => v !== "" && v != null));
  return BASE + path + (query.size ? "?" + query.toString() : "");
}
export async function get(path, params) {
  const response = await fetch(url(path, params));
  if (!response.ok) throw Error("API request failed: " + response.status);
  return response.json();
}
export async function ask(question, filters) {
  const response = await fetch(BASE + "/assistant", {
    method:"POST",headers:{"Content-Type":"application/json"},
    body:JSON.stringify({question,...Object.fromEntries(Object.entries(filters).filter(([,v])=>v))})
  });
  if (!response.ok) throw Error("Assistant request failed");
  return response.json();
}
