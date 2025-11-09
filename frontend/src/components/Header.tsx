import { motion } from "framer-motion";

export default function Header() {
  return (
    <div className="flex items-center justify-between mb-4">
      <motion.h1
        className="text-2xl font-bold"
        initial={{ opacity: 0, y: -6 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.25 }}
      >
        Chimaera Trader
      </motion.h1>
      <div className="text-xs text-slate-400">
        v6.2 • demo-safe
      </div>

    </div>
  );
}