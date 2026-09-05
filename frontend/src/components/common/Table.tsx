import React from "react";
import { twMerge } from "tailwind-merge";
import { LoadingSpinner } from "./LoadingSpinner";
import { EmptyState } from "./EmptyState";

export interface TableColumn<T> {
  header: string;
  accessorKey?: keyof T;
  cell?: (item: T) => React.ReactNode;
  className?: string;
  headerClassName?: string;
}

interface TableProps<T> {
  columns: TableColumn<T>[];
  data: T[];
  isLoading?: boolean;
  emptyMessage?: string;
  emptyDescription?: string;
  className?: string;
}

export function Table<T extends { id?: string | number }>({
  columns,
  data,
  isLoading = false,
  emptyMessage = "No records found",
  emptyDescription = "There is currently no data to display for this view.",
  className,
}: TableProps<T>) {
  if (isLoading) {
    return (
      <div className="py-12 flex justify-center items-center">
        <LoadingSpinner message="Loading records..." />
      </div>
    );
  }

  if (!data || data.length === 0) {
    return (
      <EmptyState
        title={emptyMessage}
        description={emptyDescription}
        className="py-10"
      />
    );
  }

  return (
    <div className={twMerge("w-full overflow-x-auto rounded-md border border-slate-800", className)}>
      <table className="w-full text-left text-xs border-collapse">
        <thead>
          <tr className="bg-slate-900/90 border-b border-slate-800 text-slate-400 font-semibold uppercase tracking-wider text-[10px]">
            {columns.map((col, idx) => (
              <th
                key={idx}
                className={twMerge("py-3 px-4", col.headerClassName)}
              >
                {col.header}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-800/60 bg-slate-900/30">
          {data.map((item, rowIdx) => (
            <tr
              key={item.id ? String(item.id) : rowIdx}
              className="hover:bg-slate-800/40 transition-colors group"
            >
              {columns.map((col, colIdx) => (
                <td
                  key={colIdx}
                  className={twMerge("py-3.5 px-4 text-slate-200", col.className)}
                >
                  {col.cell
                    ? col.cell(item)
                    : col.accessorKey
                    ? String(item[col.accessorKey] ?? "")
                    : null}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
