import React from 'react';

interface FieldProps extends React.InputHTMLAttributes<HTMLInputElement> {
  label: string;
  icon: string;
}

const Field: React.FC<FieldProps> = ({ label, icon, id, ...inputProps }) => {
  const inputId = id ?? `field-${label.toLowerCase().replace(/\W+/g, '-')}`;
  return (
    <div className="input-group">
      <label htmlFor={inputId} className="sr-only">{label}</label>
      <i className={`fas ${icon}`} aria-hidden="true" />
      <input id={inputId} placeholder={label} {...inputProps} />
    </div>
  );
};

export default Field;
