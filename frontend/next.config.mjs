/** @type {import('next').NextConfig} */
const nextConfig = {
  output: 'export',
  images: { unoptimized: true },
  // Static export is served by FastAPI at the same origin, so trailing
  // slashes keep the exported directory index files resolvable.
  trailingSlash: true,
};

export default nextConfig;
