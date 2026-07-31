import { App } from './app/App.ts'
import './styles/global.css'

const app = new App()
app.initialize()

window.addEventListener('beforeunload', () => {
  app.dispose()
})