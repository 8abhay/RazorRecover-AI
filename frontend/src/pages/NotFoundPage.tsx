import React from "react";
import { Link } from "react-router-dom";
import { AlertCircle, ArrowLeft } from "lucide-react";
import { Button } from "../components/common/Button";

export const NotFoundPage: React.FC = () => {
  return (
    <div className="min-h-[500px] flex flex-col items-center justify-center text-center p-6">
      <div className="w-14 h-14 rounded-full bg-slate-900 border border-slate-800 flex items-center justify-center text-slate-400 mb-4">
        <AlertCircle className="w-7 h-7 text-amber-400" />
      </div>
      <h1 className="text-2xl font-bold text-white mb-1">404 - Page Not Found</h1>
      <p className="text-xs text-slate-400 max-w-sm mb-6">
        The route you are trying to access does not exist on this dashboard.
      </p>
      <Link to="/dashboard">
        <Button
          variant="secondary"
          size="sm"
          leftIcon={<ArrowLeft className="w-4 h-4" />}
        >
          Return to Dashboard
        </Button>
      </Link>
    </div>
  );
};
