"use client"

import { createContext } from "react";
export const BillUploadDataContext = createContext();

export default function BillUploadDataProvider({ children }) {

    return (
        <BillUploadDataContext.Provider value={{}}>
            {children}
        </BillUploadDataContext.Provider>
  );
};