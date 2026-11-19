# SkillScope - Resume Analyzer & Career Pathing

SkillScope is a full-stack web application designed to analyze resumes against job descriptions, calculate match percentages, uncover missing skills, and generate personalized learning roadmaps.

- **Frontend:** Next.js 14 (App Router), Tailwind CSS, Lucide icons, Recharts
- **Backend:** Python 3 Flask, PyMuPDF, python-docx, SQLite, Gunicorn

---

## Cloud Deployment Guide (Vercel + Render)

### Step 1: Push your Code to GitHub

1. Create a new repository on [GitHub](https://github.com/new) (e.g. `skillscope`).
2. Run the following commands in this directory:
   ```bash
   git remote add origin https://github.com/<your-username>/<your-repo-name>.git
   git push -u origin main
   ```

---

### Step 2: Deploy the Backend to Render

1. Log in or sign up at [Render](https://render.com).
2. Click **New +** > **Web Service**.
3. Connect your GitHub repository.
4. Configure the settings:
   - **Name:** `skillscope-backend`
   - **Root Directory:** `backend`
   - **Runtime:** `Python 3`
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `gunicorn app:app --bind 0.0.0.0:$PORT`
   - **Instance Type:** Free
5. Under **Environment Variables**, add:
   - `PORT`: `10000`
   - `MAX_UPLOAD_MB`: `5`
   - `ALLOWED_ORIGINS`: `http://localhost:3000` *(You will update this with your Vercel URL in Step 4)*
6. Click **Create Web Service**.
7. Once deployed, copy your backend URL (e.g., `https://skillscope-backend.onrender.com`).

---

### Step 3: Deploy the Frontend to Vercel

1. Log in or sign up at [Vercel](https://vercel.com).
2. Click **Add New...** > **Project** and import your GitHub repository.
3. Configure the deployment:
   - **Framework Preset:** `Next.js`
   - **Root Directory:** Click **Edit** and choose `frontend`.
4. Under **Environment Variables**, add:
   - **Name:** `NEXT_PUBLIC_API_URL`
   - **Value:** Your Render backend URL from Step 2 (e.g. `https://skillscope-backend.onrender.com`)
5. Click **Deploy**.
6. Once deployment finishes, copy your live frontend URL (e.g., `https://skillscope-frontend.vercel.app`).

---

### Step 4: Link Frontend Domain to Backend CORS

1. Go back to your [Render Dashboard](https://dashboard.render.com).
2. Select your `skillscope-backend` service > **Environment**.
3. Update the `ALLOWED_ORIGINS` variable:
   ```
   https://your-frontend.vercel.app,http://localhost:3000
   ```
4. Save changes. Render will automatically redeploy with CORS permissions active.

Your application is now fully deployed and connected!
