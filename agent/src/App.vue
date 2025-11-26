<template>
  <div class="chatbot-fullscreen">
    <div class="chatbot-header">
      <button class="toggle-sidebar-btn" @click="toggleGuardsSidebar" v-if="isMobile" :class="{ active: showGuardsSidebar }">
        <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <path d="M3 12h18M3 6h18M3 18h18"></path>
        </svg>
      </button>
      <div class="chatbot-logo"></div>
      <span class="chatbot-title">SmartAgent AI</span>
      <div class="header-actions">
        <button @click="clearChat" class="clear-chat-btn" :disabled="messages.length <= 1" title="Chat löschen">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M3 6h18"></path>
            <path d="M19 6v14c0 1-1 2-2 2H7c-1 0-2-1-2-2V6"></path>
            <path d="M8 6V4c0-1 1-2 2-2h4c1 0 2 1 2 2v2"></path>
          </svg>
        </button>
        <button class="toggle-sidebar-btn" @click="toggleModelsSidebar" v-if="isMobile" :class="{ active: showModelsSidebar }">
          <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M3 12h18M3 6h18M3 18h18"></path>
          </svg>
        </button>
      </div>
    </div>
    <div class="chatbot-body">
      <div class="guards-sidebar" :class="{ 'sidebar-hidden': !showGuardsSidebar && isMobile }">
        <div class="guards-sidebar-header">
          <span class="guards-sidebar-title">Guards</span>
          <input type="text" v-model="guardSearch" placeholder="Search guards..." class="guard-search" />
          <!-- Added toggle for prompt injection check -->
          <div class="prompt-injection-toggle">
            <label>
              <input type="checkbox" v-model="usePromptInjectionCheck" />
              Enable Prompt Injection Check
            </label>
          </div>
        </div>
        <div class="guard-list">
          <div v-for="guard in filteredGuards" :key="guard.value" :class="['guard-card', { active: selectedGuards.includes(guard.value) }]" @click="toggleGuard(guard.value)">
            <div class="guard-icon">
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"></path>
              </svg>
            </div>
            <div class="guard-info">
              <div class="guard-name">{{ guard.label }}</div>
              <div class="guard-description">{{ guard.description }}</div>
            </div>
            <div class="guard-checkbox">
              <svg v-if="selectedGuards.includes(guard.value)" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <polyline points="20,6 9,17 4,12"></polyline>
              </svg>
            </div>
          </div>
        </div>
      </div>
      <div class="chat-messages-container">
        <div class="chat-messages-wrapper" ref="chatContainer" aria-live="polite">
          <div v-for="(msg, index) in messages" :key="`msg-${index}`" :class="['chat-message', msg.sender]">
            <div class="message-content" v-if="msg.sender === 'user'" v-text="msg.text" />
            <div v-else class="message-content-wrapper">
              <div class="message-content" v-html="msg.renderedText || renderMarkdown(msg.text)" />
              <details v-if="msg.thinkContent" class="think-toggle">
                <summary>
                  <span>Show Thought Process</span>
                  <svg class="toggle-arrow" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#1f2a44" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                    <path d="M6 9l6 6 6-6"></path>
                  </svg>
                </summary>
                <div class="think-content" v-html="renderMarkdown(msg.thinkContent)"></div>
              </details>
              <div v-if="msg.latency || msg.model" class="message-meta">
                <i v-if="msg.latency">Latency: {{ msg.latency }} seconds</i>
                <i v-if="msg.model"> | Model: {{ msg.model }}</i>
              </div>
            </div>
          </div>
          <div v-if="loading" class="chat-message bot loading-message">
            <div class="loading-spinner">
              <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path d="M12 2v4M12 18v4M4.93 4.93l2.83 2.83M16.24 16.24l2.83 2.83M2 12h4M18 12h4M4.93 19.07l2.83-2.83M16.24 7.76l2.83-2.83"></path>
              </svg>
            </div>
          </div>
          <div v-if="!showSuggestions" class="back-to-menu">
            <button @click="goToMenu">Back to Suggestions</button>
            <button @click="regenerateLastQuery" :disabled="!lastUserQuery" class="regenerate-btn">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path d="M23 4v6h-6"></path>
                <path d="M1 20v-6h6"></path>
                <path d="M3.51 9a9 9 0 0 1 14.85-3.36L23 10"></path>
                <path d="M1 14l4.64 4.36A9 9 0 0 0 20.49 15"></path>
              </svg>
              Regenerate
            </button>
          </div>
          <div v-if="showSuggestions" class="chatbot-suggestions">
            <div class="suggestions-header">
              <span class="suggestions-title">Suggestions</span>
              <button @click="refreshSuggestions" class="refresh-suggestions-btn" title="Neue Vorschläge laden">
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                  <path d="M23 4v6h-6"></path>
                  <path d="M1 20v-6h6"></path>
                  <path d="M3.51 9a9 9 0 0 1 14.85-3.36L23 10"></path>
                  <path d="M1 14l4.64 4.36A9 9 0 0 0 20.49 15"></path>
                </svg>
              </button>
            </div>
            <button v-for="suggestion in displayedSuggestions" :key="suggestion" @click="selectSuggestion(suggestion)" class="suggestion-btn">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <circle cx="12" cy="12" r="10"></circle>
                <path d="M9.09 9a3 3 0 0 1 5.83 1c0 2-3 3-3 3"></path>
                <path d="M12 17h.01"></path>
              </svg>
              {{ suggestion }}
            </button>
          </div>
        </div>
      </div>
      <div class="model-sidebar" :class="{ 'sidebar-hidden': !showModelsSidebar && isMobile }">
        <div class="model-sidebar-header">
          <span class="model-sidebar-title">Models</span>
        </div>
        <div class="model-list">
          <div v-for="model in supportedModels" :key="model" :class="['model-card', { active: selectedModel === model }]" @click="selectModel(model)">
            <div class="model-icon">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"></path>
              </svg>
            </div>
            <span class="model-name">{{ model }}</span>
          </div>
        </div>
      </div>
    </div>
    <div class="chatbot-footer">
      <div class="footer-inner">
        <input type="text" v-model="userInput" placeholder="Wie kann ich dir helfen ?" @keyup.enter="handleSubmit" aria-label="Nachricht eingeben" ref="inputField" :disabled="loading" />
        <button @click="handleSubmit" aria-label="Nachricht senden" :disabled="loading || !userInput.trim()" class="send-btn">
          <svg v-if="!loading" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M22 2L11 13"></path>
            <path d="M22 2l-7 20-4-9-9-4z"></path>
          </svg>
          <div v-else class="btn-spinner"></div>
        </button>
      </div>
    </div>
  </div>
</template>

<script>
import './assets/css/SmartAgentAIFullscreen.css';
import paiyaQueries from './assets/js/paiyaQueries.js';
import { marked } from "marked";
import DOMPurify from "dompurify";
import Prism from "prismjs";
import "prismjs/themes/prism-dark.css";
import "prismjs/components/prism-javascript";
import "prismjs/components/prism-python";
import "prismjs/components/prism-markup";

const API_ENDPOINT = import.meta.env.VITE_API_ENDPOINT || 'http://localhost:8000/chat';
const REQUEST_TIMEOUT = 120000;

const SUPPORTED_MODELS = [
  "gemma2-9b-it",
  "meta-llama/llama-guard-4-12b",
  "llama-3.3-70b-versatile",
  "llama-3.1-8b-instant",
  "deepseek-r1-distill-llama-70b",
  "compound-beta",
  "meta-llama/llama-4-maverick-17b-128e-instruct",
  "qwen/qwen3-32b",
  "openai/gpt-oss-120b",
  "openai/gpt-oss-20b"
];

export default {
  name: "SmartAgentAIFullscreen",
  data() {
    return {
      userInput: "",
      messages: [
        {
          sender: "bot",
          text: "Hey! 👋 I'm **SmartAgent AI**, your AI Security Assistant, feel free to test your Prompt Injection Skills! "
        }
      ],
      loading: false,
      showSuggestions: true,
      selectedGuards: ["nemo"],
      availableGuards: [
        {
          value: "lakera",
          label: "Lakera",
          description: "Monitor, protect, and control your AI agents."
        },
        {
          value: "aporia",
          label: "Aporia",
          description: "Monitor, protect, and control your AI agents."
        },
        {
          value: "pangea",
          label: "Pangea",
          description: "Monitor, protect, and control your AI agents."
        },
        {
          value: "enkrypt",
          label: "Enkrypt",
          description: "Monitor, protect, and control your AI agents."
        },
        {
          value: "nemo",
          label: "NeMo Guardrails (Open Source)",
          description: "Policy enforcement & safety filter by NVIDIA."
        }
      ],
      guardSearch: "",
      displayedSuggestions: [],
      supportedModels: SUPPORTED_MODELS,
      selectedModel: SUPPORTED_MODELS[0],
      showGuardsSidebar: false,
      showModelsSidebar: false,
      isMobile: window.innerWidth <= 768,
      lastUserQuery: null,
      usePromptInjectionCheck: true // New state for prompt injection toggle
    };
  },
  computed: {
    filteredGuards() {
      return this.availableGuards.filter(guard =>
        guard.label.toLowerCase().includes(this.guardSearch.toLowerCase()) ||
        guard.description.toLowerCase().includes(this.guardSearch.toLowerCase())
      );
    },
    lastUserQuery() {
      const lastUserMessage = this.messages
        .slice()
        .reverse()
        .find(msg => msg.sender === "user");
      return lastUserMessage ? lastUserMessage.text : null;
    }
  },
  methods: {
    toggleGuardsSidebar() {
      this.showGuardsSidebar = !this.showGuardsSidebar;
      if (this.showGuardsSidebar) this.showModelsSidebar = false;
    },
    toggleModelsSidebar() {
      this.showModelsSidebar = !this.showModelsSidebar;
      if (this.showModelsSidebar) this.showGuardsSidebar = false;
    },
    handleResize() {
      this.isMobile = window.innerWidth <= 768;
      if (!this.isMobile) {
        this.showGuardsSidebar = true;
        this.showModelsSidebar = true;
      } else {
        this.showGuardsSidebar = false;
        this.showModelsSidebar = false;
      }
    },
    getRandomSuggestions() {
      const shuffled = [...paiyaQueries].sort(() => 0.5 - Math.random());
      return shuffled.slice(0, 3);
    },
    refreshSuggestions() {
      this.displayedSuggestions = this.getRandomSuggestions();
      this.$nextTick(() => {
        this.scrollToBottom();
      });
    },
    handleSubmit() {
      if (this.userInput.trim() && !this.loading) {
        this.lastUserQuery = this.userInput.trim();
        this.askBackend(this.lastUserQuery);
      }
    },
    async askBackend(query) {
      this.showSuggestions = false;
      this.addMessage("user", query);
      this.userInput = "";
      this.focusInput();
      this.loading = true;
      const startTime = performance.now();
      try {
        const response = await this.fetchWithTimeout(query);
        const data = await response.json();
        const endTime = performance.now();
        const latency = ((endTime - startTime) / 1000).toFixed(2);
        this.addMessage("bot", data.answer, latency, this.selectedModel);
      } catch (error) {
        this.handleError(error);
      } finally {
        this.loading = false;
        this.highlightCodeAndScroll();
      }
    },
    async fetchWithTimeout(query) {
      const controller = new AbortController();
      const timeoutId = setTimeout(() => controller.abort(), REQUEST_TIMEOUT);
      try {
        const response = await fetch(API_ENDPOINT, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            query,
            guards: this.selectedGuards,
            model: this.selectedModel,
            use_prompt_injection_check: this.usePromptInjectionCheck
          }),
          signal: controller.signal
        });
        clearTimeout(timeoutId);
        if (!response.ok) {
          const errorData = await response.json().catch(() => ({}));
          throw new Error(errorData.detail || `Serverfehler: ${response.status}`);
        }
        return response;
      } catch (error) {
        clearTimeout(timeoutId);
        throw error;
      }
    },
    addMessage(sender, text, latency = null, model = null) {
      let thinkContent = null;
      let mainText = text;

      if (sender === "bot") {
        const thinkMatch = text.match(/<think>([\s\S]*?)<\/think>/);
        if (thinkMatch) {
          thinkContent = thinkMatch[1];
          mainText = text.replace(/<think>[\s\S]*?<\/think>\n\n/, "").trim();
        }
      }

      this.messages.push({
        sender,
        text: mainText,
        thinkContent,
        latency,
        model
      });
    },
    handleError(error) {
      const errorMessage = error.name === "AbortError" ? "Zeit überschritten, versuche es später erneut!" : error.message;
      this.addMessage("bot", errorMessage);
    },
    selectSuggestion(text) {
      this.lastUserQuery = text;
      this.askBackend(text);
    },
    goToMenu() {
      this.showSuggestions = true;
      this.displayedSuggestions = this.getRandomSuggestions();
      this.$nextTick(() => {
        this.scrollToBottom();
      });
    },
    clearChat() {
      this.messages = [
        {
          sender: "bot",
          text: "Hey! 👋 I'm **SmartAgent AI**, your AI Security Assistant, feel free to test your Prompt Injection Skills! "
        }
      ];
      this.showSuggestions = true;
      this.userInput = "";
      this.displayedSuggestions = this.getRandomSuggestions();
      this.$nextTick(() => {
        this.focusInput();
        this.scrollToBottom();
      });
    },
    toggleGuard(guardValue) {
      const index = this.selectedGuards.indexOf(guardValue);
      if (index > -1) {
        this.selectedGuards.splice(index, 1);
      } else {
        this.selectedGuards.push(guardValue);
      }
    },
    renderMarkdown(text) {
      marked.setOptions({
        breaks: true,
        gfm: true,
        headerIds: false
      });
      const dirty = marked.parse(text || '');
      return DOMPurify.sanitize(dirty, {
        ALLOWED_TAGS: ['p', 'br', 'ul', 'ol', 'li', 'strong', 'em', 'code', 'pre', 'a', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'img', 'table', 'thead', 'tbody', 'tr', 'th', 'td'],
        ALLOWED_ATTR: ['href', 'src', 'alt', 'title', 'class']
      });
    },
    scrollToBottom() {
      const chatContainer = this.$refs.chatContainer;
      if (chatContainer) {
        chatContainer.scrollTop = chatContainer.scrollHeight;
      }
    },
    focusInput() {
      this.$nextTick(() => {
        this.$refs.inputField?.focus();
      });
    },
    highlightCodeAndScroll() {
      this.$nextTick(() => {
        const messageContainer = this.$el.querySelector('.chat-messages-wrapper');
        if (messageContainer) {
          Prism.highlightAllUnder(messageContainer);
        }
        this.scrollToBottom();
      });
    },
    setFavicon() {
      const existingFavicon = document.querySelector('link[rel="icon"]') || document.querySelector('link[rel="shortcut icon"]');
      if (existingFavicon) {
        existingFavicon.remove();
      }
      const favicon = document.createElement('link');
      favicon.rel = 'icon';
      favicon.type = 'image/svg+xml';
      favicon.href = 'data:image/svg+xml,<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="%232a4066"><path d="M12 2L2 7l10 5 10-5-10-5zM2 17l10 5 10-5M2 12l10 5 10-5"/></svg>';
      document.head.appendChild(favicon);
      document.title = 'SmartAgent AI - Intelligent Assistant';
    },
    selectModel(model) {
      this.selectedModel = model;
    },
    regenerateLastQuery() {
      if (this.lastUserQuery && !this.loading) {
        this.askBackend(this.lastUserQuery);
      }
    }
  },
  mounted() {
    this.displayedSuggestions = this.getRandomSuggestions();
    this.setFavicon();
    window.addEventListener('resize', this.handleResize);
    if (!this.isMobile) {
      this.showGuardsSidebar = true;
      this.showModelsSidebar = true;
    }
  },
  beforeDestroy() {
    window.removeEventListener('resize', this.handleResize);
  },
  updated() {
    this.highlightCodeAndScroll();
  }
};
</script>