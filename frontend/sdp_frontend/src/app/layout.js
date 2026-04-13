import "./globals.css";
import GlobalDataProvider from "@/data/globalData";
import AdminViewDataProvider from "@/data/adminViewData";

export const metadata = {
  title: "Itac SDP13",
  description: "Itac SDP13",
};

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <body className="antialiased">
        <GlobalDataProvider>
          <AdminViewDataProvider>{children}</AdminViewDataProvider>
        </GlobalDataProvider>
      </body>
    </html>
  );
}
