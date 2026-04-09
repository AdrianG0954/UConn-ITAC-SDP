"use client"; // The directive must be at the very top
import { motion } from "framer-motion";

export default function SelectorButton({
  tab,
  MainContentPage,
  setMainContentPage,
}) {
  return (
    <motion.button
      whileHover={{ scale: 1.05 }}
      whileTap={{ scale: 0.95 }}
      onClick={() => setMainContentPage(tab)}
      className={`smallCardShadow h-14 w-34 rounded-md border-4 border-darker_foregrund bg-white text-black flex items-center justify-center cursor-pointer ${MainContentPage === tab ? "invert" : ""} `}
    >
      <h2 className="text-md font-mono text-text_color">{tab}</h2>
    </motion.button>
  );
}
