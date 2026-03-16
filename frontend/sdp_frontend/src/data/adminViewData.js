"use client"

import { createContext } from "react";
export const AdminViewDataContext = createContext();

export default function AdminViewDataProvider({ children }) {

    return (
        <AdminViewDataContext.Provider value={{}}>
            {children}
        </AdminViewDataContext.Provider>
  );
};