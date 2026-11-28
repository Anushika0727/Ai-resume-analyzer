import "./globals.css";
import { AuthProvider } from "@/components/AuthContext";

export const metadata = {
  title: "SkillScope — AI Career Companion & Smart Job Platform",
  description:
    "Analyze your resume, discover real matching jobs, track readiness scores, follow personalized preparation roadmaps, and manage your applications.",
};

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <body>
        <AuthProvider>{children}</AuthProvider>
      </body>
    </html>
  );
}
