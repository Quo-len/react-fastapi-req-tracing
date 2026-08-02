import { useEffect } from "react";

export interface PageMetadataOptions {
  title: string;
  description?: string;
}

const DEFAULT_TITLE = "Requirements Traceability Tool";
const DEFAULT_DESCRIPTION =
  "Automated Requirements Traceability Tool for managing software requirements, NLP tracing algorithms, and visual matrices.";

export const usePageMetadata = ({
  title,
  description,
}: PageMetadataOptions) => {
  useEffect(() => {
    const formattedTitle = title ? title : DEFAULT_TITLE;
    document.title = formattedTitle;

    const descContent = description?.trim() || DEFAULT_DESCRIPTION;
    let metaDesc = document.querySelector(
      'meta[name="description"]',
    ) as HTMLMetaElement | null;
    if (!metaDesc) {
      metaDesc = document.createElement("meta");
      metaDesc.name = "description";
      document.head.appendChild(metaDesc);
    }
    metaDesc.setAttribute("content", descContent);

    let ogTitle = document.querySelector(
      'meta[property="og:title"]',
    ) as HTMLMetaElement | null;
    if (!ogTitle) {
      ogTitle = document.createElement("meta");
      ogTitle.setAttribute("property", "og:title");
      document.head.appendChild(ogTitle);
    }
    ogTitle.setAttribute("content", formattedTitle);

    let ogDesc = document.querySelector(
      'meta[property="og:description"]',
    ) as HTMLMetaElement | null;
    if (!ogDesc) {
      ogDesc = document.createElement("meta");
      ogDesc.setAttribute("property", "og:description");
      document.head.appendChild(ogDesc);
    }
    ogDesc.setAttribute("content", descContent);

    const setMeta = (selector: string, attr: string, value: string) => {
      let el = document.querySelector(selector) as HTMLMetaElement | null;
      if (!el) {
        el = document.createElement("meta");
        el.setAttribute(
          attr === "content" ? "name" : attr,
          selector.match(/"([^"]+)"/)?.[1] || "",
        );
        document.head.appendChild(el);
      }
      el.setAttribute("content", value);
    };
    setMeta('meta[name="twitter:title"]', "name", formattedTitle);
    setMeta('meta[name="twitter:description"]', "name", descContent);
  }, [title, description]);
};
