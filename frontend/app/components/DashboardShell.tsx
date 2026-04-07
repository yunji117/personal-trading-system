"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

import ThemeToggleButton from "./ThemeToggleButton";

const NAV_ITEMS = [
  { href: "/stocks", label: "한국" },
  { href: "/account/balance/us", label: "미국 계좌잔고" },
  { href: "/order/manual", label: "수동 주문" },
  { href: "/order/history", label: "주문내역" },
];

type DashboardShellProps = {
  title: string;
  description?: string;
  actions?: React.ReactNode;
  children: React.ReactNode;
};

export default function DashboardShell({ title, description, actions, children }: DashboardShellProps) {
  const pathname = usePathname();

  return (
    <div className="dashboard-shell">
      <header className="shell-header">
        <div className="shell-header-inner">
          <div className="brand-wrap">
            <p className="brand-badge">PERSONAL TRADING</p>
            <h1 className="shell-title">{title}</h1>
            {description ? <p className="shell-description">{description}</p> : null}
          </div>
          <div className="shell-actions">
            {actions}
            <ThemeToggleButton />
          </div>
        </div>
        <nav className="shell-nav" aria-label="Primary">
          {NAV_ITEMS.map((item) => {
            const isActive = pathname === item.href;
            return (
              <Link key={item.href} href={item.href} className={isActive ? "nav-link nav-link-active" : "nav-link"}>
                {item.label}
              </Link>
            );
          })}
        </nav>
      </header>
      <main className="page-container">{children}</main>
    </div>
  );
}
