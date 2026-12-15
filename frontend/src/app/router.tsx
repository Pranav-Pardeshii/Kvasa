import { createBrowserRouter, Navigate, RouterProvider, type RouteObject } from "react-router";

import {
  FeedRoute,
  GraphRoute,
  HistoryRoute,
  LibraryRoute,
  ReaderRoute,
  SourcesPage,
  StudioRoute,
} from "../features/sources/pages/sources-page";

export const appRoutes: RouteObject[] = [
  {
    path: "/",
    element: <SourcesPage />,
    children: [
      {
        index: true,
        element: <FeedRoute />,
      },
      {
        path: "feed",
        element: <FeedRoute />,
      },
      {
        path: "library",
        element: <LibraryRoute />,
      },
      {
        path: "graph",
        element: <GraphRoute />,
      },
      {
        path: "history",
        element: <HistoryRoute />,
      },
      {
        path: "read/:sourceId",
        element: <ReaderRoute />,
      },
      {
        path: "studio/:sessionId",
        element: <StudioRoute />,
      },
      {
        path: "*",
        element: <Navigate to="/feed" replace />,
      },
    ],
  },
];

const router = createBrowserRouter(appRoutes);

export function AppRouter() {
  return <RouterProvider router={router} />;
}
