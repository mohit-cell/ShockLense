import { ReactNode } from "react";

type PanelProps = {
  eyebrow?: string;
  title: string;
  subtitle?: string;
  action?: ReactNode;
  className?: string;
  children: ReactNode;
};

const Panel = ({ eyebrow, title, subtitle, action, className, children }: PanelProps) => (
  <section className={`panel ${className ?? ""}`.trim()}>
    <header className="panel-header">
      <div>
        {eyebrow ? <p className="panel-eyebrow">{eyebrow}</p> : null}
        <h2>{title}</h2>
        {subtitle ? <p className="panel-subtitle">{subtitle}</p> : null}
      </div>
      {action ? <div className="panel-action">{action}</div> : null}
    </header>
    {children}
  </section>
);

export default Panel;
