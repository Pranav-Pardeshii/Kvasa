import { createBrowserRouter, RouterProvider } from "react-router";

import { SourcesPage } from "../features/sources/pages/sources-page";

const router = createBrowserRouter([
  {
    path: "/",
    element: <SourcesPage />,
  },
]);

export function AppRouter() {
  return <RouterProvider router={router} />;
}
