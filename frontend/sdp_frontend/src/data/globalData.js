"use client"

import { createContext, useEffect, useState } from "react";
export const GlobalDataContext = createContext();

export default function GlobalDataProvider({ children }) {
    const [MainContentPage, setMainContentPage] = useState("Dashboard");
    const [baseURL, setBaseURL] = useState("http://127.0.0.1:8080");
    const [defaultHeaders, setDefaultHeaders] = useState({
        Authorization: "Bearer token_here",
    },);


    
    return (
        <GlobalDataContext.Provider value={{MainContentPage, setMainContentPage, baseURL, defaultHeaders, setDefaultHeaders}}>
            {children}
        </GlobalDataContext.Provider>
  );
};