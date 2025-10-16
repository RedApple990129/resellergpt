# ChatGPT Clone

A pixel-perfect ChatGPT clone built with Next.js 15 and Tailwind CSS 4, replicating the exact design and styling of the original ChatGPT interface.

## Features

- ✨ Exact visual replica of ChatGPT interface
- 🎨 Responsive design with Tailwind CSS
- ⚡ Built with Next.js 15 for optimal performance
- 🔤 Custom Roboto font integration
- 🎯 Pixel-perfect styling matching the original
- 📱 Mobile-friendly responsive layout

## Getting Started

### Prerequisites

Make sure you have Node.js 18+ installed on your machine.

### Installation

1. Install dependencies:
```bash
npm install
```

2. Run the development server:
```bash
npm run dev
```

3. Open [http://localhost:3000](http://localhost:3000) in your browser to see the ChatGPT clone.

## Project Structure

```
resellergpt-frontend/
├── app/
│   ├── globals.css      # Global styles and Tailwind configuration
│   ├── layout.tsx       # Root layout component
│   └── page.tsx         # Main page component
├── components/
│   ├── Sidebar.tsx      # Left sidebar with navigation
│   └── ChatArea.tsx     # Main chat interface
├── package.json
└── README.md
```

## Components

### Sidebar
- Navigation icons and menu
- Chat history section
- User profile and upgrade section
- Hover effects and transitions

### ChatArea
- Header with user avatar
- Main input area with placeholder
- Suggestion buttons (Create image, Summarize text, Get advice, Surprise me)
- Footer disclaimer

## Technologies Used

- **Next.js 15** - React framework with App Router
- **Tailwind CSS 4** - Utility-first CSS framework
- **TypeScript** - Type-safe JavaScript
- **Roboto Font** - Google Fonts integration

## Styling Details

The clone replicates the exact styling from the original ChatGPT interface:

- Colors: Neutral grays and blacks (`#222222`, `#323232`, etc.)
- Fonts: Roboto with various weights (100, 300, 400, 500, 700, 900)
- Layout: Flexbox-based responsive design
- Icons: Custom SVG icons matching the original
- Animations: Smooth hover transitions and effects

## Scripts

- `npm run dev` - Start development server
- `npm run build` - Build for production
- `npm run start` - Start production server
- `npm run lint` - Run ESLint

## Customization

The interface is built with modular components that can be easily customized:

1. **Colors**: Update the color palette in `globals.css`
2. **Layout**: Modify component structure in `Sidebar.tsx` and `ChatArea.tsx`
3. **Typography**: Change font settings in the `@theme` section of `globals.css`

## Contributing

Feel free to contribute to this project by:

1. Forking the repository
2. Creating a feature branch
3. Making your changes
4. Submitting a pull request

## License

This project is for educational purposes and replicates the ChatGPT interface design.
