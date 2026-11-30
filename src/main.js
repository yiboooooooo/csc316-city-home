import { mount } from 'svelte';
import '@fontsource-variable/inter';
import App from './App.svelte';
import './style.css';
mount(App, { target: document.getElementById('app') });
