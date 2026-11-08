import { createBrowserRouter, RouterProvider } from "react-router";

import { ProjectsPage } from "../features/projects/pages/projects-page";

const router = createBrowserRouter([
  {
    path: "/",
    element: <ProjectsPage />,
  },
]);

export function AppRouter() {
  return <RouterProvider router={router} />;
}
