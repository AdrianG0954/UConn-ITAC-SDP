// next.config.mjs
/** @type {import('next').NextConfig} */
const nextConfig = {
  // Enable static export
  output: "export",

  // Optional: Base path if deploying to GitHub Pages or subfolder
  // basePath: "/my-repo-name",

  // Optional: Images unoptimized for static export
  images: {
    unoptimized: true,
  },
};

export default nextConfig;
