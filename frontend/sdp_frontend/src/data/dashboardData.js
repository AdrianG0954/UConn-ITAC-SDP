"use client"

import { createContext } from "react";
export const DashboardDataContext = createContext();

export default function DashboardDataProvider({ children }) {

    return (
        <DashboardDataContext.Provider value={{}}>
            {children}
        </DashboardDataContext.Provider>
  );
};