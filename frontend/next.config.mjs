/** @type {import('next').NextConfig} */
const API_INTERNAL_URL =
  process.env.FASTAPI_INTERNAL_URL ?? "http://api:8000";

const nextConfig = {
  async rewrites() {
    return [
      {
        // Proxy /api/v1/* → FastAPI, stripping the /api prefix.
        source: "/api/:path*",
        destination: `${API_INTERNAL_URL}/:path*`,
      },
    ];
  },
};

export default nextConfig;
