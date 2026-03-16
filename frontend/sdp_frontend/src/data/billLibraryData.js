"use client"

import { createContext } from "react";
export const BillLibraryDataContext = createContext();

export default function BillLibraryDataProvider({ children }) {

    return (
        <BillLibraryDataContext.Provider value={{}}>
            {children}
        </BillLibraryDataContext.Provider>
  );
};