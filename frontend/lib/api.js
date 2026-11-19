/**
 * API client for the Flask backend.
 *
 * Analysis object contract (the backend must return this shape):
 * {
 *   id, job_title, company, resume_filename, resume_summary, job_description,
 *   similarity_score,      // 0-100, TF-IDF cosine similarity (text similarity)
 *   skill_match_score,     // 0-100, matched skills / required skills
 *   overall_score,         // 0-100, weighted combination of the two
 *   matching_skills: string[], missing_skills: string[], additional_skills: string[],
 *   skills_by_category: { [category: string]: string[] },
 *   strengths: string[], suggestions: string[],
 *   experience_indicators: [{ label: string, found: boolean }],
 *   important_missing: string[],
 *   roadmap: [{ skill, priority: "high"|"medium"|"low", why, topics: string[],
 *               resources: [{ title, provider }], duration }],
 *   created_at: ISO string
 * }
 */
export const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:5001";

async function request(path, options = {}) {
  let res;
  try {
    res = await fetch(`${API_BASE}${path}`, { cache: "no-store", ...options });
  } catch {
    throw new Error("Cannot reach the backend. Start the Flask server and try again.");
  }
  let data = null;
  try { data = await res.json(); } catch { /* non-JSON response */ }
  if (!res.ok) throw new Error(data?.error || `Request failed with status ${res.status}.`);
  return data;
}

export const getHealth = () => request("/api/health");
export const getHistory = async () => (await request("/api/analysis-history")).analyses || [];
export const getAnalysis = async (id) => (await request(`/api/analysis/${id}`)).analysis;
export const deleteAnalysis = (id) => request(`/api/analysis/${id}`, { method: "DELETE" });
export const reportUrl = (id) => `${API_BASE}/api/analysis/${id}/report`;

/** Upload with progress reporting (fetch cannot report upload progress). */
export function analyzeResume({ file, jobTitle, company, jobDescription }, onProgress) {
  return new Promise((resolve, reject) => {
    const form = new FormData();
    form.append("resume", file);
    form.append("job_title", jobTitle);
    form.append("company", company || "");
    form.append("job_description", jobDescription);

    const xhr = new XMLHttpRequest();
    xhr.open("POST", `${API_BASE}/api/analyze`);
    xhr.upload.onprogress = (e) => {
      if (e.lengthComputable) onProgress?.(Math.round((e.loaded / e.total) * 100));
    };
    xhr.onload = () => {
      let data = null;
      try { data = JSON.parse(xhr.responseText); } catch { /* ignore */ }
      if (xhr.status >= 200 && xhr.status < 300 && data?.analysis) resolve(data.analysis);
      else reject(new Error(data?.error || `Analysis failed with status ${xhr.status}.`));
    };
    xhr.onerror = () => reject(new Error("Cannot reach the backend. Start the Flask server and try again."));
    xhr.send(form);
  });
}
