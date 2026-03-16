import "./globals.css";
import GlobalDataProvider from "@/data/globalData";
import AdminViewDataProvider from "@/data/adminViewData";
import BillLibraryDataProvider from "@/data/billLibraryData";
import BillUploadDataProvider from "@/data/billUploadData";
import DashboardDataProvider from "@/data/dashboardData";

export const metadata = {
  title: "Itac SDP13",
  description: "Itac SDP13",
};

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <body className="antialiased">

        <GlobalDataProvider>
          <AdminViewDataProvider>
            <BillLibraryDataProvider>
              <BillUploadDataProvider>
                <DashboardDataProvider>
                  {children}
                </DashboardDataProvider>
              </BillUploadDataProvider>
            </BillLibraryDataProvider>
          </AdminViewDataProvider>
        </GlobalDataProvider>

      </body>
    </html>
  );
}
