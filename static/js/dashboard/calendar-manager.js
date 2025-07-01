/**
 * calendar-manager.js - Gerenciamento do calendário do dashboard
 * @module Dashboard/CalendarManager
 * @requires Core/Base
 * @requires Core/Events
 * @requires Utils/DateUtils
 * @requires Utils/DOMUtils
 * @requires UI/Modals
 */
(function() {
    'use strict';

    // Garantir namespace
    window.GroupSesh = window.GroupSesh || {};
    window.GroupSesh.Dashboard = window.GroupSesh.Dashboard || {};

    // Se já existir, não redefine
    if (window.GroupSesh.Dashboard.CalendarManager) {
        console.log('[CalendarManager] Já existente, usando versão atual.');
        return;
    }

    // Injetar CSS dinâmico para garantir que os estilos funcionem imediatamente
    function ensureDashboardCalendarCSS() {
        if (document.getElementById('dashboard-calendar-dynamic-css')) {
            return;
        }
        
        console.log('[CalendarManager] Injetando CSS dinâmico para dashboard');
        const style = document.createElement('style');
        style.id = 'dashboard-calendar-dynamic-css';
        style.textContent = `
        /* Estilos dinâmicos para dashboard - aplicados imediatamente */
        .fc-day-has-participants {
            position: relative !important;
        }
        
        .fc-day-has-participants:after {
            content: "" !important;
            position: absolute !important;
            top: 0 !important;
            right: 0 !important;
            width: 0 !important;
            height: 0 !important;
            border-style: solid !important;
            border-width: 0 12px 12px 0 !important;
            border-color: transparent #198754 transparent transparent !important;
            z-index: 5 !important;
        }
        
        .participant-count {
            position: absolute !important;
            bottom: 8px !important;
            right: 8px !important;
            background-color: #198754 !important;
            color: white !important;
            border-radius: 50% !important;
            width: 24px !important;
            height: 24px !important;
            font-size: 11px !important;
            font-weight: 600 !important;
            line-height: 24px !important;
            text-align: center !important;
            box-shadow: 0 2px 4px rgba(0,0,0,0.2) !important;
            border: 2px solid white !important;
            z-index: 10 !important;
            display: block !important;
        }
        
        /* Estilos de highlight aplicados imediatamente */
        .dashboard-highlight-immediate[data-count="1"] .fc-daygrid-day-frame {
            background-color: #fff3cd !important;
            box-shadow: inset 0 0 0 2px #ffc107 !important;
            border-radius: 6px !important;
            transition: all 0.3s ease !important;
        }
        
        .dashboard-highlight-immediate[data-count="2"] .fc-daygrid-day-frame {
            background-color: #d1e7dd !important;
            box-shadow: inset 0 0 0 2px #198754 !important;
            border-radius: 6px !important;
            transition: all 0.3s ease !important;
        }
        
        .dashboard-highlight-immediate[data-count="3"] .fc-daygrid-day-frame,
        .dashboard-highlight-immediate[data-count="4"] .fc-daygrid-day-frame,
        .dashboard-highlight-immediate[data-count="5+"] .fc-daygrid-day-frame {
            background-color: #bfe5c7 !important;
            box-shadow: inset 0 0 0 2px #198754 !important;
            border-radius: 6px !important;
            transition: all 0.3s ease !important;
        }
        
        /* Estilos para o switch de highlight (funcionalidade adicional) */
        .highlight-participants .fc-daygrid-day-frame {
            transition: all 0.3s ease;
            border-radius: 6px;
        }
        
        .highlight-participants.active[data-count="1"] .fc-daygrid-day-frame {
            background-color: #fff3cd !important;
            box-shadow: inset 0 0 0 2px #ffc107;
        }
        
        .highlight-participants.active[data-count="2"] .fc-daygrid-day-frame {
            background-color: #d1e7dd !important;
            box-shadow: inset 0 0 0 2px #198754;
        }
        
        .highlight-participants.active[data-count="3"] .fc-daygrid-day-frame,
        .highlight-participants.active[data-count="4"] .fc-daygrid-day-frame,
        .highlight-participants.active[data-count="5+"] .fc-daygrid-day-frame {
            background-color: #bfe5c7 !important;
            box-shadow: inset 0 0 0 2px #198754;
        }
        `;
        document.head.appendChild(style);
    }

    /**
     * Gerenciamento do calendário do dashboard.
     * Este módulo reinicializa o calendário sempre que for chamado,
     * destruindo a instância anterior e criando uma nova a partir dos dados recebidos.
     * Também mantém os contadores dos dias conforme os dados da database.
     * @namespace CalendarManager
     */
    const CalendarManager = {
        _calendar: null,
        _availabilityData: null,

        /**
         * Inicializa o calendário.
         * Se já existir uma instância, ela é destruída antes de reinicializar.
         * @param {HTMLElement} element - Elemento do calendário
         * @returns {Object|null} Instância do calendário
         */
        init(element) {
            if (!element) {
                console.error('[CalendarManager] Elemento do calendário não encontrado.');
                return null;
            }

            try {
                // Garantir que o CSS dinâmico está carregado
                ensureDashboardCalendarCSS();
                
                // Se já existe uma instância, destrói-a
                if (this._calendar) {
                    console.log('[CalendarManager] Instância anterior encontrada. Destruindo...');
                    this._calendar.destroy();
                    this._calendar = null;
                }
                console.log('[CalendarManager] Inicializando o calendário...');
                // Cria a instância do calendário utilizando a função initCalendar do DateUtils
                this._calendar = GroupSesh.Utils.DateUtils.initCalendar(element);
                console.log('[CalendarManager] Calendário inicializado.');

                // Configura apenas o switch de destaque
                this._setupHighlightSwitch();

                return this._calendar;
            } catch (error) {
                console.error('[CalendarManager] Erro ao inicializar o calendário:', error);
                return null;
            }
        },

        /**
         * Configura o switch de destaque no calendário (ex.: highlight-switch).
         * REMOVIDO: Como os highlights são aplicados imediatamente, o toggle é desnecessário
         * @private
         */
        _setupHighlightSwitch() {
            // Toggle removido - highlights são aplicados automaticamente
            console.log('[CalendarManager] Toggle de highlight removido - estilos aplicados automaticamente');
        },

        /**
         * Mostra ou esconde o switch de highlight baseado na disponibilidade de dados.
         * REMOVIDO: Toggle não é mais necessário
         * @param {boolean} hasData - Se há dados de disponibilidade
         * @private
         */
        _toggleHighlightSwitch(hasData) {
            // Esconder o toggle completamente já que não é mais necessário
            const DOMUtils = GroupSesh.Utils.DOMUtils;
            const highlightSwitch = DOMUtils.getElementById('highlight-switch');
            const highlightContainer = highlightSwitch?.closest('.d-flex');
            
            if (highlightContainer) {
                highlightContainer.style.display = 'none';
                console.log('[CalendarManager] Toggle de highlight escondido - não é mais necessário');
            }
        },

        /**
         * Força a aplicação dos estilos no calendário quando há problemas de timing.
         * @param {Object} data - Dados de disponibilidade
         * @private
         */
        _forceStyleApplication(data) {
            if (!data || !data.availability_by_date) return;
            
            console.log('[CalendarManager] Forçando aplicação de estilos...');
            
            // Para cada data com participantes, garantir que os estilos estão aplicados
            for (const dateStr in data.availability_by_date) {
                if (Object.prototype.hasOwnProperty.call(data.availability_by_date, dateStr)) {
                    const participants = data.availability_by_date[dateStr];
                    if (Array.isArray(participants) && participants.length > 0) {
                        const count = participants.length;
                        
                        // Encontrar o elemento do dia no calendário
                        const dayElements = document.querySelectorAll(`[data-date="${dateStr}"]`);
                        dayElements.forEach(dayElement => {
                            // Aplicar classes básicas
                            dayElement.classList.add('fc-day-has-participants');
                            dayElement.classList.add('highlight-participants');
                            dayElement.classList.add('dashboard-highlight-immediate');
                            
                            // Aplicar data-count
                            const category = count >= 5 ? '5+' : count.toString();
                            dayElement.setAttribute('data-count', category);
                            
                            // Aplicar estilos via JavaScript para garantir visibilidade imediata
                            const dayFrame = dayElement.querySelector('.fc-daygrid-day-frame');
                            if (dayFrame) {
                                // Aplicar estilos baseados no count
                                let bgColor, borderColor;
                                switch(category) {
                                    case '1':
                                        bgColor = '#fff3cd';
                                        borderColor = '#ffc107';
                                        break;
                                    case '2':
                                        bgColor = '#d1e7dd';
                                        borderColor = '#198754';
                                        break;
                                    case '3':
                                    case '4':
                                    case '5+':
                                        bgColor = '#bfe5c7';
                                        borderColor = '#198754';
                                        break;
                                    default:
                                        bgColor = '';
                                        borderColor = '';
                                }
                                
                                if (bgColor) {
                                    dayFrame.style.backgroundColor = bgColor;
                                    dayFrame.style.boxShadow = `inset 0 0 0 2px ${borderColor}`;
                                    dayFrame.style.borderRadius = '6px';
                                    dayFrame.style.transition = 'all 0.3s ease';
                                }
                                
                                // Adicionar contador se não existir
                                if (!dayFrame.querySelector('.participant-count')) {
                                    const countEl = GroupSesh.Utils.DOMUtils.createElement('div', {
                                        className: 'participant-count'
                                    }, count.toString());
                                    dayFrame.appendChild(countEl);
                                }
                            }
                        });
                    }
                }
            }
            
            console.log('[CalendarManager] Estilos aplicados com sucesso.');
        },

        /**
         * Aplica estilos imediatos com múltiplas verificações de timing
         * @param {Object} data - Dados de disponibilidade
         * @private
         */
        _applyImmediateStyles(data) {
            const applyStyles = () => {
                this._forceStyleApplication(data);
            };
            
            // Aplicar estilos imediatamente
            applyStyles();
            
            // Verificações adicionais para garantir aplicação (como no create.js)
            setTimeout(applyStyles, 100);
            setTimeout(applyStyles, 250);
            setTimeout(applyStyles, 500);
            setTimeout(applyStyles, 1000);
            
            console.log('[CalendarManager] Estilos imediatos configurados com múltiplas verificações');
        },

        /**
         * Atualiza o calendário com os dados de disponibilidade.
         * Reinicializa os eventos, exibindo os contadores nos dias correspondentes.
         * @param {Object} data - Dados de disponibilidade da survey (deve conter availability_by_date e participantes)
         * @param {Function} participantClickHandler - Callback para clique em data com participantes
         */
        updateWithData(data, participantClickHandler) {
            if (!this._calendar) {
                console.warn('[CalendarManager] Calendário não inicializado. Não é possível atualizar os dados.');
                return;
            }
            if (!data || !data.availability_by_date) {
                console.warn('[CalendarManager] Dados de disponibilidade inválidos.');
                return;
            }
            
            // Verificar se há dados de disponibilidade para mostrar/esconder o switch
            const hasAvailabilityData = Object.keys(data.availability_by_date).length > 0;
            this._toggleHighlightSwitch(hasAvailabilityData);
            try {
                console.log('[CalendarManager] Atualizando calendário com novos dados...');
                // Armazena os dados para referência futura
                this._availabilityData = data;
                // Remove todos os eventos atuais
                this._calendar.removeAllEvents();
                const events = [];

                // Para cada data, cria um evento de fundo que inclui o contador
                for (const dateStr in data.availability_by_date) {
                    if (Object.prototype.hasOwnProperty.call(data.availability_by_date, dateStr)) {
                        const participants = data.availability_by_date[dateStr];
                        if (Array.isArray(participants) && participants.length > 0) {
                            events.push({
                                start: dateStr,
                                display: 'background',
                                backgroundColor: 'rgba(40, 167, 69, 0.2)',
                                extendedProps: {
                                    participants: participants,
                                    count: participants.length
                                }
                            });
                        }
                    }
                }
                console.log('[CalendarManager] Eventos a adicionar:', events);
                this._calendar.addEventSource(events);

                // Configura o handler para clique nas datas
                this._calendar.setOption('dateClick', (info) => {
                    const dateStr = info.dateStr;
                    const participants = data.availability_by_date[dateStr] || [];
                    console.log(`[CalendarManager] Data clicada: ${dateStr}, participantes:`, participants);
                    if (participants.length > 0 && typeof participantClickHandler === 'function') {
                        participantClickHandler(dateStr, participants);
                    }
                });

                // Configura a renderização dos eventos para exibir os contadores
                this._calendar.setOption('eventDidMount', (info) => {
                    if (info.event.extendedProps?.count) {
                        const count = info.event.extendedProps.count;
                        const dayElement = info.el.closest('.fc-daygrid-day');
                        if (!dayElement) return;
                        
                        // Aplicar classes e atributos imediatamente
                        dayElement.classList.add('fc-day-has-participants');
                        dayElement.classList.add('highlight-participants');
                        dayElement.classList.add('dashboard-highlight-immediate');
                        const category = count >= 5 ? '5+' : count.toString();
                        dayElement.setAttribute('data-count', category);
                        
                        const dayFrame = info.el.closest('.fc-daygrid-day-frame');
                        if (dayFrame) {
                            // Aplicar estilos via JavaScript imediatamente
                            let bgColor, borderColor;
                            switch(category) {
                                case '1':
                                    bgColor = '#fff3cd';
                                    borderColor = '#ffc107';
                                    break;
                                case '2':
                                    bgColor = '#d1e7dd';
                                    borderColor = '#198754';
                                    break;
                                case '3':
                                case '4':
                                case '5+':
                                    bgColor = '#bfe5c7';
                                    borderColor = '#198754';
                                    break;
                            }
                            
                            if (bgColor) {
                                dayFrame.style.backgroundColor = bgColor;
                                dayFrame.style.boxShadow = `inset 0 0 0 2px ${borderColor}`;
                                dayFrame.style.borderRadius = '6px';
                                dayFrame.style.transition = 'all 0.3s ease';
                            }
                            
                            let countEl = dayFrame.querySelector('.participant-count');
                            if (!countEl) {
                                countEl = GroupSesh.Utils.DOMUtils.createElement('div', {
                                    className: 'participant-count'
                                }, count.toString());
                                dayFrame.appendChild(countEl);
                            } else {
                                countEl.textContent = count.toString();
                            }
                        }
                    }
                });

                // Renderiza o calendário (chama render para aplicar as alterações)
                this._calendar.render();
                console.log('[CalendarManager] Calendário atualizado e renderizado.');

                // Aplicar estilos imediatos com múltiplas verificações
                this._applyImmediateStyles(data);

                // Notifica outros módulos que o calendário foi atualizado
                GroupSesh.Core.Events.publish('calendar:updated', events.length);
                return true;
            } catch (error) {
                console.error('[CalendarManager] Erro ao atualizar o calendário com dados:', error);
                return false;
            }
        },

        /**
         * Obtém os participantes para uma data específica.
         * @param {string} dateStr - Data ISO
         * @returns {Array} Array de participantes ou vazio
         */
        getParticipantsForDate(dateStr) {
            if (!this._availabilityData || !this._availabilityData.availability_by_date) {
                return [];
            }
            return this._availabilityData.availability_by_date[dateStr] || [];
        },

        /**
         * Obtém as datas com mais participantes.
         * @param {number} [limit=3] - Número máximo de datas para retornar
         * @returns {Array} Array de objetos {date, count, percentage, participants}
         */
        getBestDates(limit = 3) {
            if (!this._availabilityData || !this._availabilityData.availability_by_date) {
                return [];
            }
            const dateCountPairs = Object.entries(this._availabilityData.availability_by_date)
                .map(([date, participants]) => ({
                    date,
                    count: Array.isArray(participants) ? participants.length : 0,
                    participants: Array.isArray(participants) ? participants : []
                }));
            dateCountPairs.sort((a, b) => b.count - a.count);
            const totalParticipants = Object.keys(this._availabilityData.participants || {}).length;
            return dateCountPairs.slice(0, limit).map(item => ({
                date: item.date,
                count: item.count,
                percentage: totalParticipants ? Math.round((item.count / totalParticipants) * 100) : 0,
                participants: item.participants
            }));
        },

        /**
         * Destrói a instância do calendário e limpa os dados.
         */
        destroy() {
            if (this._calendar) {
                console.log('[CalendarManager] Destruindo instância do calendário.');
                this._calendar.destroy();
                this._calendar = null;
            }
            this._availabilityData = null;
        }
    };

    // Ouvinte para o evento customizado 'reinitializeCalendar'
    document.addEventListener('reinitializeCalendar', function() {
        console.log('[CalendarManager] Evento reinitializeCalendar recebido.');
        const calendarEl = document.getElementById('calendar');
        if (calendarEl) {
            console.log('[CalendarManager] Elemento do calendário encontrado. Reinicializando...');
            CalendarManager.init(calendarEl);
        } else {
            console.warn('[CalendarManager] Nenhum elemento de calendário encontrado para reinicialização.');
        }
    });

    // Exporta o módulo para o namespace global
    window.GroupSesh.Dashboard.CalendarManager = CalendarManager;
    console.log('[CalendarManager] Calendar Manager inicializado com sucesso.');
})();
