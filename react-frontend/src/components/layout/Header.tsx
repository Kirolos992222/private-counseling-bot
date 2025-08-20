import React from 'react';
import { UserButton } from '@clerk/clerk-react';

const Header: React.FC = () => {
  return (
    <header className="app-header">
      <div className="header-content">
        <div className="header-left">
          <UserButton afterSignOutUrl="/" />
        </div>
        <div className="header-center">
          <h1>Study Abroad Assistant</h1>
        </div>
        <div className="header-right">
          {/* Reserved for future features */}
        </div>
      </div>
    </header>
  );
};

export default Header;
