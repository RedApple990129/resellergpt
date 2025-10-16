import React from 'react';

const Header = () => {
    return (
        <div className="flex justify-end mt-1">
            <div className="m-2.5">
                <img
                    src="https://s.gravatar.com/avatar/97d9c4d8474ca5bedab3f1a5a9c649b3?s=480&r=pg&d=https%3A%2F%2Fcdn.auth0.com%2Favatars%2Fsh.png"
                    width="40"
                    className="rounded-full"
                    alt="User avatar"
                />
            </div>
        </div>
    );
};

export default Header; 