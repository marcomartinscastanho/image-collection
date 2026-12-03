(() => {
  const image = document.getElementById("slideshow-image");
  const stage = document.getElementById("slideshow-stage");
  const empty = document.getElementById("slideshow-empty");
  const authorCrumb = document.getElementById("author-crumb");
  const activeTagCrumbContainer = document.getElementById("active-tag-crumb-container");
  const activeTagCrumb = document.getElementById("active-tag-crumb");
  const clearTag = document.getElementById("clear-tag");
  const collectionCrumb = document.getElementById("collection-crumb");
  const pictureCrumb = document.getElementById("picture-crumb");
  const hashtagsContainer = document.getElementById("hashtags");

  const previousButton = document.getElementById("previous");
  const nextButton = document.getElementById("next");
  const playButton = document.getElementById("play-pause");
  const fullscreenButton = document.getElementById("fullscreen");

  const batchUrl = JSON.parse(document.getElementById("slideshow-batch-url").textContent);
  const params = new URLSearchParams(window.location.search);
  const activeTag = params.get("tag");

  const INTERVAL = 7000;

  let pictures = [];
  let current = 0;
  let cursor = null;
  let timer = null;
  let loadingPromise = null;
  let playing = true;
  let total = 0;

  if (activeTag) {
    clearTag.href = window.location.pathname;
    activeTagCrumb.textContent = activeTag;
    activeTagCrumbContainer.hidden = false;
  } else {
    activeTagCrumbContainer.hidden = true;
  }

  async function loadBatch() {
    if (loadingPromise) return loadingPromise;

    loadingPromise = (async () => {
      try {
        const url = new URL(batchUrl, window.location.origin);
        if (activeTag) {
          url.searchParams.set("tags__name", activeTag);
        }
        if (cursor !== null) {
          url.searchParams.set("cursor", cursor);
        }
        const response = await fetch(url);
        if (!response.ok) {
          throw new Error("Could not load pictures");
        }
        const data = await response.json();
        pictures.push(...data.results);
        cursor = data.next;
        total = data.count;
        preloadNext();
      } catch (error) {
        console.error(error);
        empty.textContent = "Could not load pictures. Please refresh.";
      }
    })();
    try {
      await loadingPromise;
    } finally {
      loadingPromise = null;
    }
  }

  function preloadNext() {
    const next = pictures[current + 1];
    if (next) {
      const preload = new Image();
      preload.src = next.url;
    }
  }

  function renderHashtags(tags) {
    console.log("tags", tags.push("butthole")); // XXX: remove
    try {
      hashtagsContainer.replaceChildren();
      tags.forEach((tag) => {
        const link = document.createElement("a");
        const url = new URL(window.location.href);
        url.searchParams.set("tag", tag);
        link.href = url.pathname + url.search;
        link.textContent = `#${tag}`;
        link.className = "text-primary-600 hover:underline mr-2";
        hashtagsContainer.appendChild(link);
      });
    } catch (error) {
      console.error(error);
    }
  }

  async function show(index) {
    if (index >= pictures.length - 5) {
      loadBatch();
    }
    if (index >= pictures.length) {
      await loadBatch();
    }
    if (!pictures.length) return;
    current = (index + pictures.length) % pictures.length;
    const picture = pictures[current];
    image.src = picture.url;
    authorCrumb.textContent = picture.author.handle;
    authorCrumb.href = picture.author.change_url;
    collectionCrumb.textContent = "Collection " + picture.collection.id;
    collectionCrumb.href = picture.collection.change_url;
    pictureCrumb.textContent = "Picture " + picture.id;
    pictureCrumb.href = picture.change_url;
    renderHashtags(picture.tags);
    image.hidden = false;
    empty.hidden = true;
    preloadNext();
  }

  function resetTimer() {
    if (!playing) return;

    clearInterval(timer);
    timer = setInterval(next, INTERVAL);
  }

  async function next() {
    if (current + 1 >= pictures.length) {
      await loadBatch();
    }
    if (current + 1 < pictures.length) {
      show(current + 1);
    }
    resetTimer();
  }

  function previous() {
    if (current > 0) {
      show(current - 1);
    }
    resetTimer();
  }

  function pause() {
    clearInterval(timer);
    timer = null;
    playing = false;
    playButton.textContent = "Play";
  }

  function play() {
    if (timer) return;
    playing = true;
    playButton.textContent = "Pause";
    timer = setInterval(next, INTERVAL);
  }

  function togglePlay() {
    playing ? pause() : play();
  }

  async function toggleFullscreen() {
    try {
      if (!document.fullscreenElement) {
        await stage.requestFullscreen();
      } else {
        await document.exitFullscreen();
      }
    } catch (error) {
      console.error("Fullscreen unavailable:", error);
    }
  }

  previousButton.addEventListener("click", previous);
  nextButton.addEventListener("click", next);
  playButton.addEventListener("click", togglePlay);
  fullscreenButton.addEventListener("click", toggleFullscreen);

  document.addEventListener("keydown", (event) => {
    if (event.target.matches("input, textarea, select")) return;
    switch (event.key) {
      case "ArrowRight":
        next();
        break;
      case "ArrowLeft":
        previous();
        break;
      case " ":
        event.preventDefault();
        togglePlay();
        break;
      case "f":
      case "F":
        toggleFullscreen();
        break;
    }
  });

  image.addEventListener("error", () => {
    empty.hidden = false;
    empty.textContent = "Unable to load this image. Skipping...";
    next();
  });

  document.addEventListener("visibilitychange", () => {
    if (document.hidden && playing) {
      clearInterval(timer);
      timer = null;
    } else if (!document.hidden && playing) {
      play();
    }
  });

  async function init() {
    await loadBatch();
    if (!pictures.length) {
      empty.textContent = "No pictures found.";
      pause();
      return;
    }
    await show(0);
    play();
  }
  init();
})();
