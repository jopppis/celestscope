# CelestScope Frontend

The frontend is built with [Vite](https://vitejs.dev/), [React](https://reactjs.org/), [TypeScript](https://www.typescriptlang.org/), [TanStack Query](https://tanstack.com/query), [TanStack Router](https://tanstack.com/router) and [Chakra UI](https://chakra-ui.com/).

## Frontend development

Before you begin, ensure that you have either the Node Version Manager (nvm) or Fast Node Manager (fnm) installed on your system.

* To install fnm follow the [official fnm guide](https://github.com/Schniz/fnm#installation). If you prefer nvm, you can install it using the [official nvm guide](https://github.com/nvm-sh/nvm#installing-and-updating).

* After installing either nvm or fnm, proceed to the `frontend` directory:

```bash
cd frontend
```

* If the Node.js version specified in the `.nvmrc` file isn't installed on your system, you can install it using the appropriate command:

```bash
# If using fnm
fnm install

# If using nvm
nvm install
```

* Once the installation is complete, switch to the installed version:

```bash
# If using fnm
fnm use

# If using nvm
nvm use
```

* Within the `frontend` directory, install the necessary NPM packages:

```bash
npm install
```

* And start the live server with the following `npm` script:

```bash
npm run dev
```

* Then open your browser at [http://localhost:5173/](http://localhost:5173/).

Notice that this live server is not running inside Docker, it's for local development, and that is the recommended workflow. Once you are happy with your frontend, you can build the frontend Docker image and start it, to test it in a production-like environment. But building the image at every change will not be as productive as running the local development server with live reload.

Check the file `package.json` to see other available options.

## Generate Client

```bash
make generate-client
```

* Commit the changes.

Notice that everytime the backend changes (changing the OpenAPI schema), you should run this command to update the frontend client.

## Testing

### Unit Tests

We use [Vitest](https://vitest.dev/) for unit testing. To run the tests:

```bash
# Using Makefile (recommended)
make frontend-test

# Or using npm directly in frontend directory
npm test
```

### End-to-End Tests

The frontend includes initial end-to-end tests using Playwright. To run the tests, you need to have the Docker Compose stack running. Start the stack with the following command:

```bash
docker compose up -d --wait celestscope_backend
```

Then, you can run the tests with the following command:

```bash
npx playwright test
```

You can also run your tests in UI mode to see the browser and interact with it running:

```bash
npx playwright test --ui
```

To update the tests, navigate to the tests directory and modify the existing test files or add new ones as needed.

For more information on writing and running Playwright tests, refer to the official [Playwright documentation](https://playwright.dev/docs/intro).

## Using a Remote backend

If you want to use a remote API, you can set the environment variable `VITE_API_URL` to the URL of the remote backend. For example, you can set it in the `src/celestscope_frontend/.env` file:

```env
VITE_API_URL=https://api.my-domain.example.com
```

Then, when you run the frontend, it will use that URL as the base URL for the API.

## Code Structure

The frontend code is structured as follows:

* `src/celestscope_frontend/src` - The main frontend code.
* `src/celestscope_frontend/src/assets` - Static assets.
* `src/celestscope_frontend/src/client` - The generated OpenAPI client.
* `src/celestscope_frontend/src/components` -  The different components of the frontend.
* `src/celestscope_frontend/src/hooks` - Custom hooks.
* `src/celestscope_frontend/src/routes` - The different routes of the frontend which include the pages.
* `src/celestscope_frontend/src/theme.tsx` - The Chakra UI custom theme.
