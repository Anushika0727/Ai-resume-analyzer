import "./globals.css";

export const metadata = {
  title: "AI Resume–Job Skill Gap Analyzer",
  description:
    "Compare your resume with a job description, see matching and missing skills, and get a personalized learning roadmap.",
};

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
