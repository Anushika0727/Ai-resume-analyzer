/**
 * API client for the SkillScope Flask backend.
 */
export const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:5001";

const TOKEN_KEY = "skillscope_auth_token";

export function getStoredToken() {
  if (typeof window === "undefined") return null;
  try {
    return window.localStorage.getItem(TOKEN_KEY);
  } catch {
    return null;
  }
}

export function setStoredToken(token) {
  if (typeof window === "undefined") return;
  try {
    if (token) window.localStorage.setItem(TOKEN_KEY, token);
    else window.localStorage.removeItem(TOKEN_KEY);
  } catch {
    // ignore storage errors
  }
}

async function request(path, options = {}) {
  const token = getStoredToken();
  const headers = { ...(options.headers || {}) };
  if (token && !headers.Authorization) {
    headers.Authorization = `Bearer ${token}`;
  }
  if (options.body && typeof options.body === "string" && !headers["Content-Type"]) {
    headers["Content-Type"] = "application/json";
  }

  let res;
  try {
    res = await fetch(`${API_BASE}${path}`, {
      cache: "no-store",
      credentials: "include",
      ...options,
      headers,
    });
  } catch {
    throw new Error("Cannot reach the backend. Start the Flask server and try again.");
  }

  let data = null;
  try {
    data = await res.json();
  } catch {
    // non-JSON response
  }

  if (!res.ok) {
    if (res.status === 401 && path !== "/api/auth/login" && path !== "/api/auth/register") {
      // keep caller informed
    }
    const err = new Error(data?.error || `Request failed with status ${res.status}.`);
    err.status = res.status;
    err.code = data?.code;
    throw err;
  }
  return data;
}

// Health
export const getHealth = () => request("/api/health");

// Auth
export async function registerUser({ full_name, email, password }) {
  const data = await request("/api/auth/register", {
    method: "POST",
    body: JSON.stringify({ full_name, email, password }),
  });
  if (data.token) setStoredToken(data.token);
  return data;
}

export async function loginUser({ email, password }) {
  const data = await request("/api/auth/login", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
  if (data.token) setStoredToken(data.token);
  return data;
}

export async function logoutUser() {
  try {
    await request("/api/auth/logout", { method: "POST" });
  } finally {
    setStoredToken(null);
  }
}

export const getMe = () => request("/api/auth/me");
export const forgotPassword = (email) =>
  request("/api/auth/forgot-password", { method: "POST", body: JSON.stringify({ email }) });
export const resetPassword = ({ token, new_password }) =>
  request("/api/auth/reset-password", { method: "POST", body: JSON.stringify({ token, new_password }) });
export const changePassword = ({ current_password, new_password }) =>
  request("/api/auth/change-password", { method: "POST", body: JSON.stringify({ current_password, new_password }) });

// Profile
export const getProfile = async () => (await request("/api/profile")).profile;
export const updateProfile = async (payload) =>
  (await request("/api/profile", { method: "PUT", body: JSON.stringify(payload) })).profile;
export const syncProfileFromResume = async (resume_id) =>
  (await request("/api/profile/sync-from-resume", { method: "POST", body: JSON.stringify({ resume_id }) })).profile;

// Resumes & Analyses (preserving existing contracts)
export const listResumes = async () => (await request("/api/resumes")).resumes || [];
export const getResume = async (id) => (await request(`/api/resumes/${id}`)).resume;
export const deleteResume = (id) => request(`/api/resumes/${id}`, { method: "DELETE" });

export const getHistory = async () => (await request("/api/analysis-history")).analyses || [];
export const getAnalysis = async (id) => (await request(`/api/analysis/${id}`)).analysis;
export const deleteAnalysis = (id) => request(`/api/analysis/${id}`, { method: "DELETE" });
export const reportUrl = (id) => `${API_BASE}/api/analysis/${id}/report`;

export async function downloadPdfReport(id) {
  const token = getStoredToken();
  const headers = token ? { Authorization: `Bearer ${token}` } : {};
  const res = await fetch(reportUrl(id), { credentials: "include", headers });
  if (!res.ok) throw new Error("Could not download PDF report.");
  const blob = await res.blob();
  const url = window.URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `skillscope-report-${id.slice(0, 8)}.pdf`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  window.URL.revokeObjectURL(url);
}

/** Upload with progress reporting for standalone + optional JD resume analysis. */
export function analyzeStandaloneResume({ file, targetRole, company, jobDescription }, onProgress) {
  return new Promise((resolve, reject) => {
    const form = new FormData();
    form.append("resume", file);
    if (targetRole) form.append("target_role", targetRole);
    if (company) form.append("company", company);
    if (jobDescription) form.append("job_description", jobDescription);

    const xhr = new XMLHttpRequest();
    xhr.open("POST", `${API_BASE}/api/resumes/analyze`);
    xhr.withCredentials = true;
    const token = getStoredToken();
    if (token) xhr.setRequestHeader("Authorization", `Bearer ${token}`);
    xhr.upload.onprogress = (e) => {
      if (e.lengthComputable) onProgress?.(Math.round((e.loaded / e.total) * 100));
    };
    xhr.onload = () => {
      let data = null;
      try {
        data = JSON.parse(xhr.responseText);
      } catch {
        // ignore
      }
      if (xhr.status >= 200 && xhr.status < 300 && data?.resume) resolve(data);
      else reject(new Error(data?.error || `Resume analysis failed with status ${xhr.status}.`));
    };
    xhr.onerror = () => reject(new Error("Cannot reach the backend. Start the Flask server and try again."));
    xhr.send(form);
  });
}

/** Legacy/targeted resume vs JD analysis (preserved). */
export function analyzeResume({ file, jobTitle, company, jobDescription }, onProgress) {
  return new Promise((resolve, reject) => {
    const form = new FormData();
    form.append("resume", file);
    form.append("job_title", jobTitle);
    form.append("company", company || "");
    form.append("job_description", jobDescription);

    const xhr = new XMLHttpRequest();
    xhr.open("POST", `${API_BASE}/api/analyze`);
    xhr.withCredentials = true;
    const token = getStoredToken();
    if (token) xhr.setRequestHeader("Authorization", `Bearer ${token}`);
    xhr.upload.onprogress = (e) => {
      if (e.lengthComputable) onProgress?.(Math.round((e.loaded / e.total) * 100));
    };
    xhr.onload = () => {
      let data = null;
      try {
        data = JSON.parse(xhr.responseText);
      } catch {
        // ignore
      }
      if (xhr.status >= 200 && xhr.status < 300 && data?.analysis) resolve(data.analysis);
      else reject(new Error(data?.error || `Analysis failed with status ${xhr.status}.`));
    };
    xhr.onerror = () => reject(new Error("Cannot reach the backend. Start the Flask server and try again."));
    xhr.send(form);
  });
}

// Jobs
export function getJobRecommendations(filters = {}) {
  const params = new URLSearchParams();
  Object.entries(filters).forEach(([k, v]) => {
    if (v !== undefined && v !== null && v !== "" && v !== false && v !== "all") {
      params.set(k, String(v));
    }
  });
  const qs = params.toString();
  return request(`/api/jobs/recommendations${qs ? `?${qs}` : ""}`);
}

export const searchJobs = ({ query, location }) =>
  request("/api/jobs/search", { method: "POST", body: JSON.stringify({ query, location }) });

export const getJobDetail = (jobId) => request(`/api/jobs/${jobId}`);
export const getJobProviders = async () => (await request("/api/jobs/providers")).providers || [];

// Roadmaps
export const generateRoadmap = async (payload) =>
  (await request("/api/roadmaps/generate", { method: "POST", body: JSON.stringify(payload) })).roadmap;
export const listRoadmaps = async () => (await request("/api/roadmaps")).roadmaps || [];
export const getRoadmap = async (id) => (await request(`/api/roadmaps/${id}`)).roadmap;
export const regenerateRoadmap = async (id, duration_weeks) =>
  (await request(`/api/roadmaps/${id}/regenerate`, { method: "POST", body: JSON.stringify({ duration_weeks }) })).roadmap;
export const toggleRoadmapTask = async (roadmapId, taskId, is_completed) =>
  (
    await request(`/api/roadmaps/${roadmapId}/tasks/${taskId}`, {
      method: "PATCH",
      body: JSON.stringify({ is_completed }),
    })
  ).roadmap;
export const deleteRoadmap = (id) => request(`/api/roadmaps/${id}`, { method: "DELETE" });

// Readiness & Dashboard
export const getReadiness = async ({ job_id, roadmap_id } = {}) => {
  const params = new URLSearchParams();
  if (job_id) params.set("job_id", job_id);
  if (roadmap_id) params.set("roadmap_id", roadmap_id);
  const qs = params.toString();
  return (await request(`/api/readiness${qs ? `?${qs}` : ""}`)).assessment;
};
export const getDashboard = async () => (await request("/api/dashboard")).dashboard;

// Applications Tracker
export const listApplications = async (status = "") => {
  const qs = status && status !== "All" ? `?status=${encodeURIComponent(status)}` : "";
  return (await request(`/api/applications${qs}`)).applications || [];
};
export const createApplication = async (payload) =>
  (await request("/api/applications", { method: "POST", body: JSON.stringify(payload) })).application;
export const updateApplication = async (id, payload) =>
  (await request(`/api/applications/${id}`, { method: "PATCH", body: JSON.stringify(payload) })).application;
export const deleteApplication = (id) => request(`/api/applications/${id}`, { method: "DELETE" });
