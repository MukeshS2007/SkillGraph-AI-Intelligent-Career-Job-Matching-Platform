import React from 'react';

export default function Card({
  children,
  title,
  subtitle,
  action,
  className = '',
  bodyClassName = '',
  headerClassName = '',
}) {
  return (
    <div
      className={`bg-white border border-slate-200/80 rounded-xl shadow-xs hover:border-slate-300 transition-colors ${className}`}
    >
      {(title || subtitle || action) && (
        <div
          className={`flex items-center justify-between px-6 py-4.5 border-b border-slate-100 ${headerClassName}`}
        >
          <div>
            {title && (
              <h3 className="text-base font-semibold text-slate-900">{title}</h3>
            )}
            {subtitle && (
              <p className="text-xs text-slate-500 mt-0.5">{subtitle}</p>
            )}
          </div>
          {action && <div className="shrink-0 ml-4">{action}</div>}
        </div>
      )}
      <div className={`p-6 ${bodyClassName}`}>{children}</div>
    </div>
  );
}
