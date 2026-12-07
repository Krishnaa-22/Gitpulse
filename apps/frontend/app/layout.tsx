import type { Metadata } from "next";
import "./globals.css";
import "@xyflow/react/dist/style.css";
import Shell from "@/components/Shell";
export const metadata:Metadata={title:"GitPulse",description:"AI-Powered Repository Intelligence & Developer Profiling Platform"};
export default function RootLayout({children}:{children:React.ReactNode}){return <html lang="en" suppressHydrationWarning><body><Shell>{children}</Shell></body></html>}
