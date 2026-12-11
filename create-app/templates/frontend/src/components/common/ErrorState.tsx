import { requestCopy } from '../../services/requestLanguage';

interface ErrorStateProps {
  message: string;
  onRetry?: () => void;
}

export function ErrorState({ message, onRetry }: ErrorStateProps) {
  return (
    <div className="state-panel state-panel-error">
      <p role="alert">{message}</p>
      {onRetry ? (
        <button className="secondary-button" onClick={onRetry} type="button">
          {requestCopy().retry}
        </button>
      ) : null}
    </div>
  );
}
