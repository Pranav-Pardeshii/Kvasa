export const DOMAIN_PIGMENTS: Record<string, string> = {
  tech: "text-[var(--oil-prussian)] bg-[var(--oil-prussian-wash)]",
  science: "text-[var(--oil-viridian)] bg-[var(--oil-viridian-wash)]",
  psychology: "text-[var(--oil-ochre)] bg-[var(--oil-ochre-wash)]",
  economics: "text-[var(--oil-umber)] bg-[var(--oil-umber-wash)]",
  philosophy: "text-[var(--oil-sienna)] bg-[var(--oil-sienna-wash)]",
};

export function getDomainPigmentClass(domain?: string): string {
  return (
    (domain && DOMAIN_PIGMENTS[domain]) ||
    "text-[var(--oil-prussian)] bg-[var(--oil-prussian-wash)]"
  );
}
