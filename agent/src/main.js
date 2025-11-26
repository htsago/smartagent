import { createApp } from 'vue';
import App from './App.vue';
import Prism from 'prismjs';
import 'prismjs/themes/prism.css';
import 'prismjs/themes/prism-dark.css';
import './assets/css/SmartAgentAIFullscreen.css';
import VueMarkdownIt from 'vue-markdown-it';
Prism.highlightAll();

const app = createApp(App);
app.use(VueMarkdownIt);
app.mount('#app');