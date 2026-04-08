"use client";

import Link from "next/link";
import { usePathname, useSearchParams } from "next/navigation";

import ThemeToggleButton from "./ThemeToggleButton";

type NavItem = {
  href: string;
  label: string;
  basePath: string;
  market?: "KR" | "US";
};

const NAV_ITEMS: NavItem[] = [
  { href: "/", label: "홈", basePath: "/" },
  { href: "/stocks?market=KR", label: "한국", basePath: "/stocks", market: "KR" },
  { href: "/stocks?market=US", label: "미국", basePath: "/stocks", market: "US" },
  { href: "/account/balance", label: "계좌잔고", basePath: "/account/balance" },
  { href: "/order/manual", label: "수동 주문", basePath: "/order/manual" },
  { href: "/order/history", label: "주문 내역", basePath: "/order/history" },
  { href: "/favorites", label: "즐겨찾기", basePath: "/favorites" },
];

type DashboardShellProps = {
  title: string;
  description?: string;
  actions?: React.ReactNode;
  children: React.ReactNode;
};

export default function DashboardShell({ title, description, actions, children }: DashboardShellProps) {
  const pathname = usePathname();
  const searchParams = useSearchParams();
  const marketParam = (searchParams.get("market") ?? "").trim().toUpperCase();

  const isNavActive = (item: NavItem): boolean => {
    if (item.basePath !== pathname) {
      return false;
    }

    if (!item.market) {
      return true;
    }

    if (item.market === "KR") {
      return marketParam === "" || marketParam === "KR";
    }

    return marketParam === item.market;
  };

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
            const isActive = isNavActive(item);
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
